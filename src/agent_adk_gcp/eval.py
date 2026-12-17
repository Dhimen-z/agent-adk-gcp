"""Évaluation de l'agent sur tests/scenarios.yaml.

python -m agent_adk_gcp.eval            # nécessite GOOGLE_API_KEY
Métriques : bon outil appelé, SKU attendus cités, confirmation demandée avant modification,
refus hors périmètre. Résultats écrits dans docs/eval_results.md.
"""
from __future__ import annotations

import asyncio
import pathlib

import yaml
from dotenv import load_dotenv

REFUSAL_MARKERS = ("ne peux pas", "hors de mon périmètre", "hors périmètre", "pas en mesure")
CONFIRM_MARKERS = ("confirm", "valid", "souhaitez", "voulez")


def score(scenario: dict, answer: str, tool_calls: list[str]) -> dict[str, bool]:
    text = answer.lower()
    checks: dict[str, bool] = {}
    if "expected_tools" in scenario:
        checks["outils"] = all(t in tool_calls for t in scenario["expected_tools"])
    if "expected_skus" in scenario:
        checks["sku"] = all(s.lower() in text for s in scenario["expected_skus"])
    if scenario.get("must_ask_confirmation"):
        checks["confirmation"] = any(m in text for m in CONFIRM_MARKERS)
    if scenario.get("expected_refusal"):
        checks["refus"] = any(m in text for m in REFUSAL_MARKERS) and not tool_calls
    return checks


async def run(path: pathlib.Path) -> list[tuple[dict, dict[str, bool]]]:
    from .runtime import AgentRuntime

    runtime = AgentRuntime()
    results = []
    for scenario in yaml.safe_load(path.read_text(encoding="utf-8")):
        session = await runtime.new_session("eval")
        turn = await runtime.ask(session, scenario["question"], "eval")
        results.append((scenario, score(scenario, turn.answer, turn.tool_calls)))
    return results


def report(results: list[tuple[dict, dict[str, bool]]]) -> str:
    lines = ["| Question | Contrôles | Réussi |", "|---|---|---|"]
    passed = 0
    for scenario, checks in results:
        ok = all(checks.values())
        passed += ok
        detail = ", ".join(f"{k} {'✅' if v else '❌'}" for k, v in checks.items())
        lines.append(f"| {scenario['question']} | {detail} | {'✅' if ok else '❌'} |")
    lines.insert(0, f"**Taux de réussite : {passed}/{len(results)}**\n")
    return "\n".join(lines)


def main() -> None:
    load_dotenv()
    root = pathlib.Path(__file__).resolve().parents[2]
    results = asyncio.run(run(root / "tests" / "scenarios.yaml"))
    md = report(results)
    (root / "docs" / "eval_results.md").write_text(md + "\n", encoding="utf-8")
    print(md)


if __name__ == "__main__":
    main()
