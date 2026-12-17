"""Runner ADK partagé par la CLI, l'API et l'évaluation."""
from __future__ import annotations

from dataclasses import dataclass, field

APP_NAME = "agent-adk-gcp"


@dataclass
class Turn:
    answer: str
    tool_calls: list[str] = field(default_factory=list)


class AgentRuntime:
    def __init__(self) -> None:
        from google.adk.runners import Runner
        from google.adk.sessions import InMemorySessionService

        from .agent import build_agent
        from .tracing import setup_tracing

        self.tracing = setup_tracing()
        self.sessions = InMemorySessionService()
        self.runner = Runner(agent=build_agent(), app_name=APP_NAME, session_service=self.sessions)

    async def new_session(self, user_id: str = "user") -> str:
        session = await self.sessions.create_session(app_name=APP_NAME, user_id=user_id)
        return session.id

    async def ask(self, session_id: str, message: str, user_id: str = "user") -> Turn:
        from google.genai import types

        content = types.Content(role="user", parts=[types.Part(text=message)])
        turn = Turn(answer="")
        async for event in self.runner.run_async(user_id=user_id, session_id=session_id, new_message=content):
            for call in event.get_function_calls() or []:
                turn.tool_calls.append(call.name)
            if event.is_final_response() and event.content and event.content.parts:
                turn.answer = "".join(p.text or "" for p in event.content.parts)
        return turn
