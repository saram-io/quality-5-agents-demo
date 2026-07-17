
from pathlib import Path
from pypdf import PdfReader
from tools.vector import get_qdrant, get_model, ensure_collection
import uuid, re

def parse_pdf(path: Path):
    reader = PdfReader(str(path))
    text = ""
    for p in reader.pages:
        text += (p.extract_text() or "") + "\n"
    m = re.match(r"(SOP-\d+)", path.name)
    doc_id = m.group(1) if m else path.stem
    return {"doc_id": doc_id, "text": text, "path": str(path)}

def chunk_text(doc, size=500, overlap=50):
    words = doc["text"].split()
    chunks = []
    for i in range(0, len(words), size-overlap):
        chunk_words = words[i:i+size]
        if len(chunk_words) < 20:
            continue
        chunk_text = " ".join(chunk_words)
        header = f"Document: {doc['doc_id']} | "
        chunks.append({"id": str(uuid.uuid4()), "text": header + chunk_text, "metadata": {"doc_id": doc["doc_id"], "type": "sop", "source": doc["path"]}})
    return chunks

def run_ingestion(sops_dir="/app/sample_data/sops"):
    sops_path = Path(sops_dir)
    if not sops_path.exists():
        sops_path = Path("sample_data/sops")
    client = get_qdrant()
    ensure_collection(client)
    try:
        client.delete_collection("quality_kb")
        ensure_collection(client)
    except:
        pass
    model = get_model()
    all_chunks = []
    for pdf in sops_path.glob("*.pdf"):
        print(f"Parsing {pdf.name}")
        doc = parse_pdf(pdf)
        chunks = chunk_text(doc)
        all_chunks.extend(chunks)
        print(f"  -> {len(chunks)} chunks")
    from tools.trackwise import load_deviations
    df = load_deviations()
    for _, row in df.iterrows():
        text = f"[Deviation {row['record_id']} | {row['classification']} | Product {row['product']} | Description: {row['description']} | Root Cause: {row['root_cause']} | Status {row['status']}]"
        all_chunks.append({"id": row['record_id'], "text": text, "metadata": {"doc_id": row['record_id'], "type": "deviation", "product": row['product'], "classification": row['classification']}})
    texts = [c["text"] for c in all_chunks]
    embeddings = model.encode(texts).tolist()
    from qdrant_client.models import PointStruct
    points = [PointStruct(id=c["id"], vector=emb, payload={"text": c["text"], **c["metadata"]}) for c, emb in zip(all_chunks, embeddings)]
    client.upsert(collection_name="quality_kb", points=points)
    print(f"Ingested {len(points)} points")
    return len(points)

if __name__ == "__main__":
    run_ingestion()
