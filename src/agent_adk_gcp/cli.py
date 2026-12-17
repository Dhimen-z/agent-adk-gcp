"""Terminal : une question en argument, ou une conversation interactive (même session).

python -m agent_adk_gcp.cli "Quels produits laitiers ont une fiche incomplète ?"
python -m agent_adk_gcp.cli            # mode interactif, 'q' pour quitter
"""
from __future__ import annotations

import asyncio
import sys

from dotenv import load_dotenv


async def main_async(args: list[str]) -> None:
    from .runtime import AgentRuntime

    runtime = AgentRuntime()
    session_id = await runtime.new_session("cli")
    if args:
        print((await runtime.ask(session_id, " ".join(args), "cli")).answer)
        return
    while True:
        message = input("vous > ").strip()
        if message.lower() in {"q", "quit", "exit"}:
            break
        turn = await runtime.ask(session_id, message, "cli")
        if turn.tool_calls:
            print(f"   [outils : {', '.join(turn.tool_calls)}]")
        print(f"agent > {turn.answer}\n")


def main() -> None:
    load_dotenv()
    asyncio.run(main_async(sys.argv[1:]))


if __name__ == "__main__":
    main()
