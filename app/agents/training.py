
from pydantic_ai import Agent, RunContext
from pydantic import BaseModel, Field
from typing import List
from .base import get_ollama_model, SYSTEM_PROMPTS
from tools.vector import search_qdrant
from tools.trackwise import load_training

class QuizQ(BaseModel):
    question: str
    options: List[str]
    answer: str

class TrainingAnswer(BaseModel):
    role: str
    required_sops: List[str]
    summary: str
    quiz: List[QuizQ]

def get_training_agent():
    agent = Agent(get_ollama_model(), output_type=TrainingAnswer, system_prompt=SYSTEM_PROMPTS["training"])
    @agent.tool
    def get_training_matrix(ctx: RunContext[None], role: str) -> str:
        import pandas as pd
        df = load_training()
        filtered = df[df['role'].str.contains(role, case=False, na=False)] if not df.empty else df
        return filtered.to_string() if not filtered.empty else "No training matrix found"
    @agent.tool
    def get_sop_content(ctx: RunContext[None], sop_id: str) -> str:
        docs = search_qdrant(sop_id, top_k=3, filter_type="sop")
        return "\n".join([d['text'][:800] for d in docs])
    return agent
