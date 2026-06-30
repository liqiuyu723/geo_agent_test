"""Geology Knowledge Q&A Agent — FastAPI backend (bilingual EN/ZH).

A lightweight, offline question-answering agent over a curated bilingual
geology knowledge base. Matching is done with a transparent keyword/overlap
scoring function (no external API or model required).

Language handling: the user's question language is auto-detected by the
presence of CJK characters. Chinese questions get Chinese answers; English
questions get English answers. Both share the same underlying entries.
"""
from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any, Literal

from fastapi import FastAPI
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

BASE_DIR = Path(__file__).resolve().parent
KB_PATH = BASE_DIR / "data" / "geology_kb.json"
SYNONYMS_PATH = BASE_DIR / "data" / "synonyms.json"
STATIC_DIR = BASE_DIR / "static"

# English stop words ignored when scoring, so common words don't dominate.
STOP_WORDS_EN = {
    "a", "an", "the", "is", "are", "was", "were", "be", "been", "of", "to",
    "in", "on", "for", "and", "or", "what", "how", "why", "when", "where",
    "which", "who", "do", "does", "did", "it", "its", "that", "this", "these",
    "those", "with", "as", "at", "by", "from", "i", "me", "my", "you", "your",
    "can", "could", "would", "should", "about", "tell", "explain", "between",
}

# Common Chinese function-word bigrams to drop. We rely on bigram tokens for
# Chinese matching (since single characters are too noisy), so this is the
# right granularity to filter at.
STOP_WORDS_ZH = {
    "什么", "怎么", "怎样", "如何", "为什么", "为啥", "是啥", "请问",
    "可以", "能否", "知道", "告诉", "解释", "区别", "不同", "之间",
}

LATIN_RE = re.compile(r"[a-z0-9]+")
CJK_RE = re.compile(r"[一-鿿]+")
HAS_CJK_RE = re.compile(r"[一-鿿]")


def detect_lang(text: str) -> Literal["zh", "en"]:
    """Return 'zh' if the text contains any CJK character, else 'en'."""
    return "zh" if HAS_CJK_RE.search(text or "") else "en"


def _tokenize(text: str) -> list[str]:
    """Split text into searchable tokens.

    For Latin script: lowercase alphanumeric words.
    For Chinese: each run of CJK characters contributes both single
    characters (unigrams) and overlapping two-character bigrams. Bigrams
    are what actually drive matching since single characters are filtered
    out by the length>1 rule in _content_tokens.
    """
    text = (text or "").lower()
    tokens: list[str] = LATIN_RE.findall(text)
    for run in CJK_RE.findall(text):
        tokens.extend(list(run))  # unigrams (filtered later by length)
        for i in range(len(run) - 1):
            tokens.append(run[i : i + 2])  # bigrams
    return tokens


def _content_tokens(text: str) -> set[str]:
    """Tokenize and drop stop words and length-1 tokens (noise)."""
    out: set[str] = set()
    for t in _tokenize(text):
        if len(t) <= 1:
            continue
        if t in STOP_WORDS_EN or t in STOP_WORDS_ZH:
            continue
        out.add(t)
    return out


def _load_synonyms(path: Path) -> dict[str, list[str]]:
    """Load and flatten the synonym table into a single alias->terms map.

    The file groups aliases by language for readability, but matching is
    language-agnostic so we merge both groups. Returns {} if the file is
    missing, so the agent still runs without it.
    """
    if not path.exists():
        return {}
    raw = json.loads(path.read_text(encoding="utf-8"))
    flat: dict[str, list[str]] = {}
    for lang_key in ("zh", "en"):
        for alias, terms in raw.get(lang_key, {}).items():
            flat[alias.lower()] = [t.lower() for t in terms]
    return flat


SYNONYMS = _load_synonyms(SYNONYMS_PATH)


def expand_with_synonyms(question: str, base_tokens: set[str]) -> set[str]:
    """Add canonical-term tokens for any synonym alias found in the question.

    An alias matches if it appears as a substring of the (lowercased) question,
    which handles Chinese (no word boundaries) and multi-word English aliases
    alike. The canonical terms are tokenized the same way as KB content so the
    added tokens line up with what entries actually store.
    """
    if not SYNONYMS:
        return base_tokens
    q_lower = (question or "").lower()
    expanded = set(base_tokens)
    for alias, terms in SYNONYMS.items():
        if alias and alias in q_lower:
            for term in terms:
                expanded |= _content_tokens(term)
    return expanded


class KnowledgeBase:
    """Loads geology entries and scores them against a user question."""

    def __init__(self, path: Path) -> None:
        raw = json.loads(path.read_text(encoding="utf-8"))
        self.meta: dict[str, Any] = raw.get("meta", {})
        self.entries: list[dict[str, Any]] = raw.get("entries", [])
        # Pre-compute searchable token sets across BOTH languages so a single
        # entry is reachable from either an English or a Chinese question.
        for entry in self.entries:
            phrases = (
                [entry["question"], entry.get("question_zh", "")]
                + entry.get("keywords", [])
                + entry.get("keywords_zh", [])
                + [entry.get("topic", ""), entry.get("topic_zh", "")]
            )
            joined = " ".join(p for p in phrases if p)
            entry["_tokens"] = _content_tokens(joined)
            entry["_phrases"] = [p.lower() for p in phrases if p]

    def search(self, question: str, top_k: int = 3) -> list[dict[str, Any]]:
        """Return up to top_k entries scored by relevance, best first."""
        lang = detect_lang(question)
        q_lower = (question or "").lower()
        q_tokens = _content_tokens(question)
        # Broaden recall: pull in canonical terms for any synonym alias the
        # user typed (e.g. 石头 -> 岩石, "stone" -> "rock").
        q_tokens = expand_with_synonyms(question, q_tokens)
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
            confidence = min(1.0, score / (len(q_tokens) + 2))
            if lang == "zh":
                topic = entry.get("topic_zh") or entry["topic"]
                q_display = entry.get("question_zh") or entry["question"]
                a_display = entry.get("answer_zh") or entry["answer"]
            else:
                topic = entry["topic"]
                q_display = entry["question"]
                a_display = entry["answer"]
            results.append(
                {
                    "id": entry["id"],
                    "topic": topic,
                    "question": q_display,
                    "answer": a_display,
                    "score": round(score, 2),
                    "confidence": round(confidence, 2),
                }
            )
        return results


kb = KnowledgeBase(KB_PATH)
app = FastAPI(
    title="Geology Knowledge Q&A Agent",
    description="Offline bilingual (EN/ZH) geology question-answering over a curated knowledge base.",
    version="2.0.0",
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
    lang: Literal["zh", "en"]
    best: Match | None = None
    related: list[Match] = []


FALLBACK_EN = (
    "I don't have a confident answer for that in my geology knowledge base yet. "
    "Try rephrasing, or ask about rocks, minerals, plate tectonics, earthquakes, "
    "volcanoes, geologic time, weathering, fossils, or groundwater."
)
FALLBACK_ZH = (
    "我在地质知识库里没找到把握很高的答案。可以换个说法再问，"
    "或试试这些话题：岩石、矿物、板块构造、地震、火山、地质年代、风化与侵蚀、化石、地下水。"
)


@app.get("/api/topics")
def topics(lang: str = "zh") -> dict[str, Any]:
    """List the topics and sample questions available in the KB.

    Pass ?lang=en for English, defaults to Chinese (the primary UI language).
    """
    is_zh = lang.lower().startswith("zh")
    seen: dict[str, list[str]] = {}
    for entry in kb.entries:
        topic = (entry.get("topic_zh") if is_zh else entry["topic"]) or entry["topic"]
        q = (entry.get("question_zh") if is_zh else entry["question"]) or entry["question"]
        seen.setdefault(topic, []).append(q)
    return {"meta": kb.meta, "topics": seen, "count": len(kb.entries), "lang": "zh" if is_zh else "en"}


@app.post("/api/ask", response_model=AskResponse)
def ask(req: AskRequest) -> AskResponse:
    """Answer a geology question from the knowledge base."""
    question = (req.question or "").strip()
    lang = detect_lang(question)
    fallback = FALLBACK_ZH if lang == "zh" else FALLBACK_EN

    if not question:
        return AskResponse(question=question, answer=fallback, matched=False, lang=lang)

    results = kb.search(question, top_k=3)
    if not results or results[0]["score"] < 1:
        return AskResponse(question=question, answer=fallback, matched=False, lang=lang)

    best = results[0]
    related = [Match(**r) for r in results[1:]]
    return AskResponse(
        question=question,
        answer=best["answer"],
        matched=True,
        lang=lang,
        best=Match(**best),
        related=related,
    )


@app.get("/")
def index() -> FileResponse:
    return FileResponse(STATIC_DIR / "index.html")


# Serve the static frontend (CSS/JS) under /static.
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")
