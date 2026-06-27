from shared.mcp.bootstrap import init_tools
from shared.mcp.registry import get_tool
from shared.mcp.tools.mood_engine import MoodEngineInput


def test_mood_engine_deterministic():
    init_tools()
    engine = get_tool("mood_engine")
    out = engine(MoodEngineInput(mood_score=4, stress_level=2, sleep_hours=7))
    assert 0 <= out.live_score <= 100
    assert "mood" in out.factors


def test_health_route():
    from fastapi.testclient import TestClient
    from gateway.main import app

    client = TestClient(app)
    r = client.get("/api/health")
    assert r.status_code == 200
    assert r.json()["status"] == "ok"
