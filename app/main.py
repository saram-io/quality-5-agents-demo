
import streamlit as st
import os, asyncio
from dotenv import load_dotenv
from tools.langfuse_tracer import init_otel, get_langfuse
from ingestion.pipeline import run_ingestion
from tools.vector import search_qdrant
from agents.navigator import get_navigator_agent
from agents.deviation_finder import get_deviation_agent
from agents.training import get_training_agent
from agents.complaint_triage import get_complaint_agent
from agents.audit import get_audit_agent

load_dotenv()
init_otel()
langfuse = get_langfuse()

st.set_page_config(page_title="Quality 5 Agents - Local LLM Demo", layout="wide")
st.title("Quality 5 Agents - Qwen2.5:7B Local + Langfuse + Qdrant")

with st.sidebar:
    st.header("System Status")
    st.write(f"Ollama: {os.getenv('OLLAMA_BASE_URL')}")
    st.write(f"Qdrant: {os.getenv('QDRANT_URL')}")
    st.write(f"Langfuse: {os.getenv('LANGFUSE_HOST')}")
    st.write(f"Model: {os.getenv('OLLAMA_MODEL')}")
    if st.button("Re-run Ingestion"):
        with st.spinner("Ingesting SOPs + TrackWise into Qdrant..."):
            count = run_ingestion()
        st.success(f"Ingested {count} chunks")
    st.markdown("---")
    st.markdown("**Langfuse** http://localhost:3000")
    st.markdown("**Qdrant** http://localhost:6333/dashboard")
    st.markdown("**Ollama** http://localhost:11434")

tab1, tab2, tab3, tab4, tab5 = st.tabs(["1. Knowledge Navigator", "2. Deviation Finder", "3. Training Co-pilot", "4. Complaint Triage", "5. Audit Readiness"])

with tab1:
    st.subheader("1. Quality Knowledge Navigator (SOP Q&A)")
    st.caption("RAG with citation - Works great with 7B")
    q = st.text_input("Ask SOP question", "What is timeline for Major deviation closure?", key="nav_q")
    if st.button("Ask Navigator", key="nav_btn"):
        with st.spinner("Qwen2.5:7B thinking..."):
            docs = search_qdrant(q, top_k=5, filter_type="sop")
            for d in docs:
                with st.expander(f"{d['metadata'].get('doc_id')} Score {d['score']:.2f}"):
                    st.write(d['text'])
            try:
                agent = get_navigator_agent()
                result = asyncio.run(agent.run(q))
                ans = result.output
                st.success(ans.answer)
                for c in ans.citations:
                    st.write(f"- {c.sop_id} {c.section} | {c.source}")
                st.metric("Confidence", ans.confidence)
            except Exception as e:
                st.error(f"LLM failed: {e} - Showing fallback")
                st.write(docs[0]['text'] if docs else "No docs")

with tab2:
    st.subheader("2. Similar Deviation Finder")
    st.caption("Find similar past deviations - Great with 7B")
    q = st.text_area("Describe new deviation", "Bioburden excursion 12 CFU in Grade C during buffer prep of mAb-142, operator says gloves were wet", key="dev_q")
    if st.button("Find Similar", key="dev_btn"):
        with st.spinner("Searching TrackWise..."):
            try:
                agent = get_deviation_agent()
                result = asyncio.run(agent.run(q))
                ans = result.output
                st.write(ans.summary)
                st.dataframe([d.model_dump() for d in ans.similar_deviations])
                st.info(ans.recommendation)
            except Exception as e:
                st.error(f"Error: {e}")
                from tools.trackwise import search_deviations
                st.dataframe(search_deviations(q))

with tab3:
    st.subheader("3. Training Co-pilot")
    st.caption("Role-based SOP training + quiz - Great with 7B")
    role = st.selectbox("Select Role", ["Manufacturing Operator", "QC Analyst", "QA Specialist"], key="train_role")
    if st.button("Get Training Plan", key="train_btn"):
        with st.spinner("Generating training plan..."):
            try:
                agent = get_training_agent()
                result = asyncio.run(agent.run(f"Role: {role}"))
                ans = result.output
                st.write(f"**Role:** {ans.role}")
                st.write(f"**Required SOPs:** {', '.join(ans.required_sops)}")
                st.write(ans.summary)
                for quiz in ans.quiz:
                    with st.expander(quiz.question):
                        st.write(quiz.options)
                        st.write(f"Answer: {quiz.answer}")
            except Exception as e:
                st.error(f"Error: {e}")

with tab4:
    st.subheader("4. Complaint Triage")
    st.caption("Classify complaint - Great with 7B")
    comp = st.text_area("Complaint text", "Customer reports vial with black particles in mAb-142 lot A123, patient had mild redness", key="comp_q")
    if st.button("Triage Complaint", key="comp_btn"):
        with st.spinner("Triaging..."):
            try:
                agent = get_complaint_agent()
                result = asyncio.run(agent.run(comp))
                ans = result.output
                st.json(ans.model_dump())
            except Exception as e:
                st.error(f"Error: {e}")

with tab5:
    st.subheader("5. Audit Readiness")
    st.caption("Gap analysis for inspection - Great with 7B")
    audit_type = st.selectbox("Audit Type", ["FDA Pre-Approval", "Internal GMP", "Customer Audit"], key="audit_type")
    if st.button("Check Readiness", key="audit_btn"):
        with st.spinner("Checking open records..."):
            try:
                agent = get_audit_agent()
                result = asyncio.run(agent.run(f"Audit type: {audit_type}, site Dublin"))
                ans = result.output
                st.metric("Open Major Deviations", ans.open_major_deviations)
                st.metric("Readiness Score", f"{ans.readiness_score}%")
                st.write(ans.summary)
                for gap in ans.gaps:
                    st.write(f"- **{gap.area}**: {gap.count} - {gap.details}")
            except Exception as e:
                st.error(f"Error: {e}")
                from tools.trackwise import load_deviations
                st.dataframe(load_deviations())

st.markdown("---")
st.caption("All 5 agents run locally on Qwen2.5:7B via Ollama. No data leaves your machine. Traces in Langfuse at http://localhost:3000")
