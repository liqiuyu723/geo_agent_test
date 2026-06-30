# 🪨 Geology Knowledge Q&A Agent / 地质知识问答智能体

A lightweight, **offline**, **bilingual (English / 中文)** geology question-answering
agent with a simple chat web UI. Ask about rocks, minerals, plate tectonics,
earthquakes, volcanoes, geologic time, weathering, fossils, groundwater, and more.
Answers come from a curated knowledge base — **no API key or external model required**.

一个轻量、离线、**支持中英双语**的地质知识问答智能体，自带聊天式网页界面。
内置岩石、矿物、板块构造、地震、火山、地质年代、风化侵蚀、化石、地下水等主题的精选问答。
**无需 API key，无需联网**。

Built with FastAPI (Python) and a small vanilla-JS frontend.

## Features

- 💬 Chat-style web interface with sample questions
- 🌏 **Bilingual: ask in English or 中文, the agent replies in the same language**
- 🔍 Transparent keyword/overlap scoring (Latin tokens + CJK unigram/bigram)
- 📚 21 curated Q&A entries across 10 topics, fully bilingual
- 🧪 Test suite with `pytest` (14 tests covering EN/ZH)
- 🔌 Clean JSON API (`/api/ask`, `/api/topics`) you can call from other apps
- 🌐 Fully offline — no API keys, no network calls at runtime

## Quick start

```bash
# 1. (optional) create a virtual environment
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate

# 2. install dependencies
#    On Python 3.14, force prebuilt wheels to avoid compiling pydantic-core from source:
pip install --only-binary :all: -r requirements.txt
#    On Python 3.12 / 3.13 a plain install is fine:
#    pip install -r requirements.txt

# 3. run the app
uvicorn app:app --reload

# 4. open the UI
#    http://127.0.0.1:8000
```

## API

### `POST /api/ask`

```json
// request
{ "question": "What are the three types of rocks?" }

// response
{
  "question": "What are the three types of rocks?",
  "answer": "There are three main rock types ...",
  "matched": true,
  "best": { "id": "rock-types", "topic": "Rocks", "confidence": 0.83, "score": 6.0, ... },
  "related": [ ... ]
}
```

### `GET /api/topics`

Returns the available topics, sample questions, and entry count.

## Project structure

```
.
├── app.py                  # FastAPI backend + keyword-scoring search
├── data/
│   └── geology_kb.json     # curated geology knowledge base
├── static/
│   ├── index.html          # chat UI
│   ├── style.css
│   └── app.js
├── tests/
│   └── test_app.py         # pytest suite
├── requirements.txt
├── LICENSE                 # MIT
└── README.md
```

## How it works

The agent detects the question language by the presence of Chinese characters,
tokenizes the question, and scores each knowledge-base entry by:

1. **Token overlap** with the entry's questions, keywords, and topic — in both
   languages, so an entry is reachable from an English *or* Chinese question.
   English uses lowercase word tokens; Chinese uses character bigrams.
2. A **phrase bonus** when a keyword phrase appears verbatim in the question.

The best-scoring entry is returned in the question's language (Chinese question →
Chinese answer). If nothing scores above the threshold, the agent returns a helpful
fallback instead of guessing.

## Running tests

```bash
pytest -q
```

## Extending the knowledge base

Add a new object to the `entries` array in `data/geology_kb.json` (keep both languages):

```json
{
  "id": "unique-slug",
  "topic": "Minerals",
  "topic_zh": "矿物",
  "question": "Canonical question?",
  "question_zh": "规范的中文问题？",
  "keywords": ["alt phrasing", "synonyms", "key terms"],
  "keywords_zh": ["别名", "同义词", "关键词"],
  "answer": "The answer text.",
  "answer_zh": "中文答案。"
}
```

Restart the server and the new entry is searchable immediately.

## Reference resources

This project was scaffolded as an original work. The following open resources are
useful for verifying facts or expanding the knowledge base further (confirm each
project's current license before reusing its content):

- **USGS — U.S. Geological Survey** — https://www.usgs.gov/ — public-domain geoscience
  data, glossaries, and educational materials (U.S. federal works).
- **USGS MRDATA** — https://mrdata.usgs.gov/ — mineral resources and geologic map data.
- **Wikidata** — https://www.wikidata.org/ — structured mineral/rock facts (CC0).
- **Wikipedia geology glossaries** — https://en.wikipedia.org/ — definitions (CC BY-SA).
- **Crystallography Open Database (COD)** — https://www.crystallography.net/cod/ — open
  mineral/crystal structures.
- **K2 (geoscience LLM project)** — https://github.com/davendw49/k2 — an open
  geoscience-adapted language model and the GeoBench QA benchmark, for a more
  advanced ML-based approach.

> Note: the curated answers in `data/geology_kb.json` are written in this project's
> own words from general geoscience knowledge and are not copied from the sources above.

## License

MIT — see [LICENSE](LICENSE).
