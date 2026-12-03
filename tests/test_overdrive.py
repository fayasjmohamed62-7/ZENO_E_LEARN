import json
from pathlib import Path
from fastapi.testclient import TestClient
from app.main import app
from app.db import init_db
from app.schemas import ZenoTurnResponse
from app.services.structured_llm import parse_or_fallback_zeno_turn, repair_json_string
from app.services.learning_memory import LearningMemoryService

client = TestClient(app)

def test_schema_validation_from_fixture():
    fixture_path = Path(__file__).parent / "fixtures" / "zeno_turn_sample.json"
    raw = fixture_path.read_text(encoding="utf-8")
    parsed = ZenoTurnResponse.model_validate_json(raw)
    assert parsed.title == "Binary Search"
    assert len(parsed.concept_chips) == 2
    assert parsed.widgets[0].type == "quiz"

def test_malformed_json_recovery():
    malformed = """```json
    {
      "title": "Recursion",
      "explanation_md": "A function calling itself.",
      "concept_chips": [],
    }
    ```"""
    repaired = repair_json_string(malformed)
    assert repaired.startswith("{")
    parsed = parse_or_fallback_zeno_turn(malformed, mode_used="quick", depth_level="student")
    assert parsed.title == "Recursion"
    assert "calling itself" in parsed.explanation_md

def test_plain_text_fallback():
    raw = "Just a plain markdown answer without any JSON."
    parsed = parse_or_fallback_zeno_turn(raw, mode_used="deep", depth_level="engineer")
    assert parsed.title == "ZENO Study Note"
    assert parsed.explanation_md == raw
    assert len(parsed.next_actions) > 0

def test_learning_memory_and_constellation():
    init_db()
    LearningMemoryService.clear_learning_memory()
    LearningMemoryService.upsert_concept_node("Binary Search", "Algorithms", "O(log n) search", "exploring")
    LearningMemoryService.add_concept_edge("Algorithms", "Binary Search", "contains")
    attempt = LearningMemoryService.record_quiz_attempt(
        topic="Binary Search",
        question="Worst case?",
        selected_option="O(n)",
        correct_option="O(log n)",
        confidence="certain",
        is_correct=False,
        correction="Halves search space each step",
    )
    assert attempt["blind_spot_detected"] is True
    constellation = LearningMemoryService.get_constellation()
    assert len(constellation["nodes"]) >= 2
    assert len(constellation["edges"]) >= 1
    snippets = LearningMemoryService.get_relevant_memory_snippets("Binary Search", limit=3)
    assert len(snippets) >= 1

def test_health_and_constellation_endpoints():
    res_health = client.get("/api/health")
    assert res_health.status_code == 200
    res_const = client.get("/api/memory/constellation")
    assert res_const.status_code == 200
    assert "nodes" in res_const.json()

