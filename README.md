# 🪨 Geology Knowledge Q&A Agent

A lightweight, **offline** geology question-answering agent with a simple chat web UI.
Ask about rocks, minerals, plate tectonics, earthquakes, volcanoes, geologic time,
weathering, fossils, groundwater, and more. Answers come from a curated knowledge
base — **no API key or external model required**.

Built with FastAPI (Python) and a small vanilla-JS frontend.

## Features

- 💬 Chat-style web interface with sample questions
- 🔍 Transparent keyword/overlap scoring over a curated geology knowledge base
- 📚 20+ curated Q&A entries across 9 topics
- 🧪 Test suite with `pytest`
- 🔌 Clean JSON API (`/api/ask`, `/api/topics`) you can call from other apps
- 🌐 Fully offline — no API keys, no network calls at runtime

## Quick start

```bash
# 1. (optional) create a virtual environment
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate

# 2. install dependencies
pip install -r requirements.txt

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

The agent tokenizes the user's question (dropping common stop words) and scores
each knowledge-base entry by:

1. **Token overlap** with the entry's question, keywords, and topic.
2. A **phrase bonus** when a keyword phrase appears verbatim in the question.

The best-scoring entry is returned as the answer, with related entries as
follow-ups. If nothing scores above the threshold, the agent returns a helpful
fallback instead of guessing.

## Running tests

```bash
pytest -q
```

## Extending the knowledge base

Add a new object to the `entries` array in `data/geology_kb.json`:

```json
{
  "id": "unique-slug",
  "topic": "Minerals",
  "question": "Canonical question?",
  "keywords": ["alt phrasing", "synonyms", "key terms"],
  "answer": "The answer text."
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
