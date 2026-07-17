
from pydantic_ai import Agent, RunContext
from pydantic import BaseModel, Field
from typing import List
from .base import get_ollama_model, SYSTEM_PROMPTS
from tools.trackwise import search_deviations
from tools.vector import search_qdrant

class SimilarDeviation(BaseModel):
    record_id: str
    classification: str
    product: str
    root_cause: str
    linked_capa: str = ""

class DeviationAnswer(BaseModel):
    summary: str
    similar_deviations: List[SimilarDeviation]
    recommendation: str

def get_deviation_agent():
    agent = Agent(get_ollama_model(), output_type=DeviationAnswer, system_prompt=SYSTEM_PROMPTS["deviation_finder"])
    @agent.tool
    def find_similar(ctx: RunContext[None], description: str) -> str:
        recs = search_deviations(description, top_k=5)
        qdrant_recs = search_qdrant(description, top_k=5, filter_type="deviation")
        out = "\n".join([f"{r['record_id']} | {r['classification']} | {r['product']} | {r['description']} | Root Cause {r['root_cause']} | CAPA {r['linked_capa']}" for r in recs])
        out += "\n\nVector matches:\n" + "\n".join([d['text'] for d in qdrant_recs])
        return out
    return agent
