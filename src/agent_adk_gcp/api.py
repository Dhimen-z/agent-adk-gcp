"""API FastAPI : POST /chat (conversation multi-tours), GET /health (Cloud Run)."""
from __future__ import annotations

from contextlib import asynccontextmanager

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field


class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=2000)
    session_id: str | None = None


class ChatResponse(BaseModel):
    session_id: str
    answer: str
    tool_calls: list[str]


@asynccontextmanager
async def lifespan(app: FastAPI):
    load_dotenv()
    if not hasattr(app.state, "runtime"):
        from .runtime import AgentRuntime

        app.state.runtime = AgentRuntime()
    app.state.sessions = set()
    yield


app = FastAPI(title="agent-adk-gcp", lifespan=lifespan)


@app.get("/health")
def health() -> dict:
    return {"status": "ok"}


@app.post("/chat", response_model=ChatResponse)
async def chat(req: ChatRequest) -> ChatResponse:
    runtime = app.state.runtime
    session_id = req.session_id
    if session_id is None:
        session_id = await runtime.new_session()
        app.state.sessions.add(session_id)
    elif session_id not in app.state.sessions:
        raise HTTPException(status_code=404, detail="Session inconnue")
    turn = await runtime.ask(session_id, req.message)
    return ChatResponse(session_id=session_id, answer=turn.answer, tool_calls=turn.tool_calls)
