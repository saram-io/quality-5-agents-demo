
from pydantic_ai import Agent, RunContext
from pydantic import BaseModel, Field
from typing import List
from .base import get_ollama_model, SYSTEM_PROMPTS
from tools.vector import search_qdrant

class Citation(BaseModel):
    sop_id: str
    section: str = ""
    source: str = ""

class CitedAnswer(BaseModel):
    answer: str = Field(max_length=600)
    citations: List[Citation]
    confidence: float = Field(ge=0, le=1)
    abstained: bool = False

def get_navigator_agent():
    agent = Agent(get_ollama_model(), output_type=CitedAnswer, system_prompt=SYSTEM_PROMPTS["navigator"])
    @agent.tool
    def retrieve_sops(ctx: RunContext[None], query: str) -> str:
        docs = search_qdrant(query, top_k=5, filter_type="sop")
        return "\n\n".join([f"[{d['metadata'].get('doc_id')} Score {d['score']:.2f}] {d['text']}" for d in docs])
    return agent
