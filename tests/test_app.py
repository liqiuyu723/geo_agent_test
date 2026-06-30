"""Tests for the bilingual geology Q&A agent."""
from fastapi.testclient import TestClient

from app import app, kb, detect_lang, _tokenize, SYNONYMS, expand_with_synonyms

client = TestClient(app)


def test_kb_loaded():
    assert len(kb.entries) >= 15
    assert kb.meta.get("title")
    # every entry should have Chinese fields
    for e in kb.entries:
        assert e.get("question_zh")
        assert e.get("answer_zh")


def test_detect_lang():
    assert detect_lang("岩石分为哪三大类？") == "zh"
    assert detect_lang("what are rocks") == "en"
    assert detect_lang("") == "en"


def test_tokenize_chinese_bigrams():
    toks = _tokenize("岩石")
    assert "岩石" in toks  # bigram present


def test_topics_endpoint_zh():
    res = client.get("/api/topics?lang=zh")
    assert res.status_code == 200
    body = res.json()
    assert body["count"] == len(kb.entries)
    assert "岩石" in body["topics"]


def test_topics_endpoint_en():
    res = client.get("/api/topics?lang=en")
    body = res.json()
    assert "Rocks" in body["topics"]


# --- English questions -> English answers ---

def test_ask_rock_types_en():
    res = client.post("/api/ask", json={"question": "What are the three types of rocks?"})
    body = res.json()
    assert body["matched"] is True
    assert body["lang"] == "en"
    assert body["best"]["id"] == "rock-types"
    assert "igneous" in body["answer"].lower()


def test_ask_plate_tectonics_en():
    res = client.post("/api/ask", json={"question": "Explain plate tectonics"})
    body = res.json()
    assert body["matched"] is True
    assert body["best"]["topic"] == "Plate Tectonics"


# --- Chinese questions -> Chinese answers ---

def test_ask_rock_types_zh():
    res = client.post("/api/ask", json={"question": "岩石分为哪三大类？"})
    body = res.json()
    assert body["matched"] is True
    assert body["lang"] == "zh"
    assert body["best"]["id"] == "rock-types"
    assert "岩浆岩" in body["answer"]


def test_ask_earthquake_zh():
    res = client.post("/api/ask", json={"question": "地震是怎么发生的？"})
    body = res.json()
    assert body["matched"] is True
    assert body["lang"] == "zh"
    assert body["best"]["id"] == "earthquakes"
    assert "断层" in body["answer"]


def test_ask_earth_age_zh():
    res = client.post("/api/ask", json={"question": "地球的年龄是多少"})
    body = res.json()
    assert body["matched"] is True
    assert "45" in body["answer"]


def test_ask_mineral_zh():
    res = client.post("/api/ask", json={"question": "什么是矿物"})
    body = res.json()
    assert body["matched"] is True
    assert body["best"]["id"] == "minerals-definition"


# --- Fallback / edge cases ---

def test_ask_empty_question():
    res = client.post("/api/ask", json={"question": "   "})
    body = res.json()
    assert body["matched"] is False


def test_ask_off_topic_fallback_zh():
    res = client.post("/api/ask", json={"question": "今天天气怎么样"})
    body = res.json()
    assert body["matched"] is False
    assert body["lang"] == "zh"
    assert "地质知识库" in body["answer"]


def test_ask_off_topic_fallback_en():
    res = client.post("/api/ask", json={"question": "What is the best pizza topping?"})
    body = res.json()
    assert body["matched"] is False
    assert "knowledge base" in body["answer"].lower()


# --- Synonym expansion ---

def test_synonyms_loaded():
    assert SYNONYMS, "synonym table should be loaded"
    assert "石头" in SYNONYMS


def test_expand_adds_canonical_tokens():
    # 石头 is not in any entry, but its canonical 岩石 is.
    expanded = expand_with_synonyms("石头怎么分类", set())
    assert "岩石" in expanded


def test_ask_synonym_zh_stone():
    # "石头怎么分类" should now reach the rock-types entry via 石头 -> 岩石.
    res = client.post("/api/ask", json={"question": "石头怎么分类？"})
    body = res.json()
    assert body["matched"] is True
    assert body["best"]["id"] == "rock-types"


def test_ask_synonym_zh_groundwater_level():
    # 潜水面 -> 地下水位 (groundwater entry)
    res = client.post("/api/ask", json={"question": "潜水面是什么意思"})
    body = res.json()
    assert body["matched"] is True
    assert body["best"]["id"] == "groundwater"


def test_ask_synonym_en_stone():
    res = client.post("/api/ask", json={"question": "how are stones classified"})
    body = res.json()
    assert body["matched"] is True
    assert body["best"]["id"] == "rock-types"
