
from pydantic_ai import Agent, RunContext
from pydantic import BaseModel, Field
from typing import List
from .base import get_ollama_model, SYSTEM_PROMPTS
from tools.trackwise import load_deviations

class AuditGap(BaseModel):
    area: str
    count: int
    details: str

class AuditAnswer(BaseModel):
    summary: str
    open_major_deviations: int
    gaps: List[AuditGap]
    readiness_score: float = Field(ge=0, le=100)

def get_audit_agent():
    agent = Agent(get_ollama_model(), output_type=AuditAnswer, system_prompt=SYSTEM_PROMPTS["audit"])
    @agent.tool
    def get_open_records(ctx: RunContext[None], site: str = "Dublin") -> str:
        df = load_deviations()
        if df.empty:
            return "No deviations"
        open_df = df[df['status'].str.contains("Open", case=False, na=False)]
        return open_df.to_string() if not open_df.empty else "No open deviations"
    return agent
