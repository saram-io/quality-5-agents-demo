
from pydantic_ai import Agent, RunContext
from pydantic import BaseModel, Field
from .base import get_ollama_model, SYSTEM_PROMPTS

class ComplaintTriage(BaseModel):
    product: str
    severity: str = Field(description="Minor, Major, Critical")
    complaint_code: str
    reportable_fda: str = Field(description="Yes/No")
    immediate_action: str
    similar_sop: str = ""

def get_complaint_agent():
    agent = Agent(get_ollama_model(), output_type=ComplaintTriage, system_prompt=SYSTEM_PROMPTS["complaint_triage"])
    @agent.tool
    def get_sop_for_complaint(ctx: RunContext[None], query: str) -> str:
        from tools.vector import search_qdrant
        docs = search_qdrant(query, top_k=2, filter_type="sop")
        return "\n".join([d['text'] for d in docs])
    return agent
