"""Tests for the geology Q&A agent."""
from fastapi.testclient import TestClient

from app import app, kb

client = TestClient(app)


def test_kb_loaded():
    assert len(kb.entries) >= 15
    assert kb.meta.get("title")


def test_topics_endpoint():
    res = client.get("/api/topics")
    assert res.status_code == 200
    body = res.json()
    assert body["count"] == len(kb.entries)
    assert "Rocks" in body["topics"]


def test_ask_rock_types():
    res = client.post("/api/ask", json={"question": "What are the three types of rocks?"})
    assert res.status_code == 200
    body = res.json()
    assert body["matched"] is True
    assert body["best"]["id"] == "rock-types"
    assert "igneous" in body["answer"].lower()


def test_ask_plate_tectonics():
    res = client.post("/api/ask", json={"question": "Explain plate tectonics"})
    body = res.json()
    assert body["matched"] is True
    assert body["best"]["topic"] == "Plate Tectonics"


def test_ask_earthquake_keyword():
    res = client.post("/api/ask", json={"question": "what causes earthquakes?"})
    body = res.json()
    assert body["matched"] is True
    assert "fault" in body["answer"].lower()


def test_ask_empty_question():
    res = client.post("/api/ask", json={"question": "   "})
    body = res.json()
    assert body["matched"] is False


def test_ask_off_topic_fallback():
    res = client.post("/api/ask", json={"question": "What is the best pizza topping?"})
    body = res.json()
    assert body["matched"] is False
    assert "knowledge base" in body["answer"].lower()
