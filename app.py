"""Geology Knowledge Q&A Agent — FastAPI backend.

A lightweight, offline question-answering agent over a curated geology
knowledge base. Matching is done with a transparent keyword/overlap scoring
function (no external API or model required).
"""
from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

from fastapi import FastAPI
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

BASE_DIR = Path(__file__).resolve().parent
KB_PATH = BASE_DIR / "data" / "geology_kb.json"
STATIC_DIR = BASE_DIR / "static"

# English stop words ignored when scoring, so common words don't dominate.
STOP_WORDS = {
    "a", "an", "the", "is", "are", "was", "were", "be", "been", "of", "to",
    "in", "on", "for", "and", "or", "what", "how", "why", "when", "where",
    "which", "who", "do", "does", "did", "it", "its", "that", "this", "these",
    "those", "with", "as", "at", "by", "from", "i", "me", "my", "you", "your",
    "can", "could", "would", "should", "about", "tell", "explain", "between",
}


def _tokenize(text: str) -> list[str]:
    """Lowercase and split text into alphanumeric word tokens."""
    return re.findall(r"[a-z0-9]+", text.lower())


def _content_tokens(text: str) -> set[str]:
    """Tokenize and drop stop words."""
    return {t for t in _tokenize(text) if t not in STOP_WORDS and len(t) > 1}


class KnowledgeBase:
    """Loads geology entries and scores them against a user question."""

    def __init__(self, path: Path) -> None:
        raw = json.loads(path.read_text(encoding="utf-8"))
        self.meta: dict[str, Any] = raw.get("meta", {})
        self.entries: list[dict[str, Any]] = raw.get("entries", [])
        # Pre-compute searchable token sets and phrase lists per entry.
        for entry in self.entries:
            phrases = [entry["question"]] + entry.get("keywords", [])
            entry["_tokens"] = _content_tokens(
                " ".join(phrases) + " " + entry.get("topic", "")
            )
            entry["_phrases"] = [p.lower() for p in phrases]

    def search(self, question: str, top_k: int = 3) -> list[dict[str, Any]]:
        """Return up to top_k entries scored by relevance, best first."""
        q_lower = question.lower()
        q_tokens = _content_tokens(question)
        scored: list[tuple[float, dict[str, Any]]] = []

        for entry in self.entries:
            score = 0.0
            # Token overlap: the core signal.
            overlap = q_tokens & entry["_tokens"]
            score += len(overlap)
            # Phrase bonus: a keyword phrase appearing verbatim is strong.
            for phrase in entry["_phrases"]:
                if len(phrase) > 3 and phrase in q_lower:
                    score += 3.0
            if score > 0:
                scored.append((score, entry))

        scored.sort(key=lambda pair: pair[0], reverse=True)
        results = []
        for score, entry in scored[:top_k]:
            # Confidence: overlap relative to how many query words we matched.
            confidence = min(1.0, score / (len(q_tokens) + 2))
            results.append(
                {
                    "id": entry["id"],
                    "topic": entry["topic"],
                    "question": entry["question"],
                    "answer": entry["answer"],
                    "score": round(score, 2),
                    "confidence": round(confidence, 2),
                }
            )
        return results


kb = KnowledgeBase(KB_PATH)
app = FastAPI(
    title="Geology Knowledge Q&A Agent",
    description="Offline geology question-answering over a curated knowledge base.",
    version="1.0.0",
)


class AskRequest(BaseModel):
    question: str


class Match(BaseModel):
    id: str
    topic: str
    question: str
    answer: str
    score: float
    confidence: float


class AskResponse(BaseModel):
    question: str
    answer: str
    matched: bool
    best: Match | None = None
    related: list[Match] = []


FALLBACK = (
    "I don't have a confident answer for that in my geology knowledge base yet. "
    "Try rephrasing, or ask about rocks, minerals, plate tectonics, earthquakes, "
    "volcanoes, geologic time, weathering, fossils, or groundwater."
)


@app.get("/api/topics")
def topics() -> dict[str, Any]:
    """List the topics and sample questions available in the KB."""
    seen: dict[str, list[str]] = {}
    for entry in kb.entries:
        seen.setdefault(entry["topic"], []).append(entry["question"])
    return {"meta": kb.meta, "topics": seen, "count": len(kb.entries)}


@app.post("/api/ask", response_model=AskResponse)
def ask(req: AskRequest) -> AskResponse:
    """Answer a geology question from the knowledge base."""
    question = (req.question or "").strip()
    if not question:
        return AskResponse(question=question, answer=FALLBACK, matched=False)

    results = kb.search(question, top_k=3)
    if not results or results[0]["score"] < 1:
        return AskResponse(question=question, answer=FALLBACK, matched=False)

    best = results[0]
    related = [Match(**r) for r in results[1:]]
    return AskResponse(
        question=question,
        answer=best["answer"],
        matched=True,
        best=Match(**best),
        related=related,
    )


@app.get("/")
def index() -> FileResponse:
    return FileResponse(STATIC_DIR / "index.html")


# Serve the static frontend (CSS/JS) under /static.
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")
