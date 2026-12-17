from fastapi.testclient import TestClient

from agent_adk_gcp import api
from agent_adk_gcp.eval import report, score
from agent_adk_gcp.runtime import Turn


class FakeRuntime:
    def __init__(self):
        self.n = 0

    async def new_session(self, user_id="user"):
        self.n += 1
        return f"s{self.n}"

    async def ask(self, session_id, message, user_id="user"):
        return Turn(answer=f"echo:{message}", tool_calls=["search_products"])


def make_client():
    api.app.state.runtime = FakeRuntime()
    return TestClient(api.app)


def test_health_and_chat_session():
    with make_client() as client:
        assert client.get("/health").json() == {"status": "ok"}
        first = client.post("/chat", json={"message": "lait"}).json()
        assert first["answer"] == "echo:lait" and first["tool_calls"] == ["search_products"]
        again = client.post("/chat", json={"message": "suite", "session_id": first["session_id"]})
        assert again.status_code == 200
        assert client.post("/chat", json={"message": "x", "session_id": "inconnue"}).status_code == 404
        assert client.post("/chat", json={"message": ""}).status_code == 422


def test_score_and_report():
    s = {"question": "q", "expected_tools": ["audit_product"], "expected_skus": ["LAI-002"]}
    assert score(s, "La fiche LAI-002 est incomplète", ["audit_product"]) == {"outils": True, "sku": True}
    refusal = {"question": "poème", "expected_refusal": True}
    assert score(refusal, "Je ne peux pas aider sur ce sujet.", []) == {"refus": True}
    assert score(refusal, "Voici un poème", []) == {"refus": False}
    assert "1/2" in report([(s, {"outils": True}), (refusal, {"refus": False})])
