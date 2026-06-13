# Weekly Arxiv Summary

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![Stars](https://img.shields.io/github/stars/cyMichael/ArXiv-Summary?style=social)](https://github.com/cyMichael/ArXiv-Summary/stargazers)
[![Forks](https://img.shields.io/github/forks/cyMichael/ArXiv-Summary?style=social)](https://github.com/cyMichael/ArXiv-Summary/network/members)
[![Watchers](https://img.shields.io/github/watchers/cyMichael/ArXiv-Summary?style=social)](https://github.com/cyMichael/ArXiv-Summary/watchers)

**Repository:** https://github.com/cyMichael/ArXiv-Summary
## Demo

An interactive **slide deck** (`docs/slides/`) walks through the problem, architecture, animated pipeline, and UI. Built with [Reveal.js](https://revealjs.com/) — press **`→`** to advance, or click **▶** for autoplay.

| | |
|---|---|
| **GitHub Pages** | https://cyMichael.github.io/ArXiv-Summary/slides/ |
| **Local** | `cd docs/slides && python3 -m http.server 8080` → http://localhost:8080 |


A local web app that fetches recent arxiv papers by **topic** and **date range**,
summarizes them with a **pluggable open-source LLM backend** (Ollama by default,
Hugging Face optional), and exports a **Weekly Summary** and/or a **Literature
Review** as **LaTeX `.tex` source + a compiled PDF**. Every run is stored in a
**browsable SQLite archive**.

Everything runs on your machine. With the default Ollama backend, no paper text
ever leaves your laptop.

![Weekly Arxiv Summary — web UI](docs/screenshot.png)

> Enable Pages under **Settings → Pages → Build from branch `main` / `/docs`** if the online link is not live yet.

```
┌────────────┐   /api/fetch     ┌──────────────┐   arxiv API
│  React UI  │ ───────────────► │   FastAPI    │ ───────────► arxiv.org
│ (Vite/TW)  │   /api/generate  │   backend    │   Ollama / Hugging Face (LLM)
│  :5173     │ ◄─── SSE ──────  │   :8000      │ ───────────► Tectonic (PDF)
└────────────┘                  └──────┬───────┘
                                       │ SQLite + data/outputs/<run>/{*.tex,refs.bib,*.pdf}
                                       ▼
                                  browsable archive
```

## Features

- **Topics = the arxiv taxonomy** — grouped, searchable multi-select (cs.\*, stat.\*, eess.\*, math, physics, q-bio, q-fin, econ).
- **Date range** with quick presets (last 7 / 14 / 30 days).
- **Choose your LLM backend at runtime** — Ollama (local, default) or Hugging Face (cloud, opt-in). The model dropdown is populated live from whatever you have available.
- **Two output modes** (pick either or both): Weekly Summary and Literature Review.
- **LaTeX + PDF** — `.tex` source, a generated `refs.bib`, and a Tectonic-compiled PDF. If PDF compilation fails, the `.tex` is still saved.
- **Live progress** over Server-Sent Events while papers are summarized and PDFs compiled.
- **SQLite archive** — every run's papers and outputs are saved and re-loadable.

## Prerequisites

| Tool | Why | Install |
|------|-----|---------|
| [uv](https://docs.astral.sh/uv/) | Python deps / runner | `brew install uv` |
| Node 18+ & npm | Frontend | `brew install node` |
| [Ollama](https://ollama.com) | Default local LLM backend | `brew install --cask ollama-app` |
| [Tectonic](https://tectonic-typesetting.github.io/) | Compile `.tex` → PDF | `brew install tectonic` |

> **Note on Ollama:** install the **`ollama-app` cask**, not the `ollama` formula.
> The formula's bottle (0.30.x) ships without its `llama-server` runner and fails
> with a 500 on inference; the app bundle includes it.

## Setup

```bash
git clone https://github.com/cyMichael/ArXiv-Summary.git
cd ArXiv-Summary

# 1. Backend deps (Python is pinned to 3.12 via .python-version)
cd backend
uv sync
cp .env.example .env        # edit if you want Hugging Face / a custom Ollama host
cd ..

# 2. Frontend deps
cd frontend
npm install
cd ..

# 3. Start Ollama and pull at least one model
ollama serve &              # if not already running as a service
ollama pull qwen2.5:1.5b    # small + fast; or qwen2.5:7b / llama3.2:3b for better quality
```

## Run

```bash
./dev.sh
```

Then open **http://localhost:5173**. (`dev.sh` starts the FastAPI backend on
:8000 and the Vite dev server on :5173; the frontend proxies `/api` to the
backend.) Ollama must be running separately.

To run the pieces by hand:

```bash
# backend
cd backend && uv run uvicorn app.main:app --reload --port 8000
# frontend (another terminal)
cd frontend && npm run dev
```

### Run as a single local server

Build the frontend once and let FastAPI serve it alongside the API on one port —
the simplest way to keep it running on your own machine (no Vite dev server, one
command):

```bash
cd frontend && npm run build
cd ../backend && STATIC_DIR="$(pwd)/../frontend/dist" uv run uvicorn app.main:app --port 8000
# open http://localhost:8000
```

## Usage

1. Pick one or more **topics** and a **date range** (or a preset).
2. Click **Fetch papers** — they appear in the center, expandable.
3. Choose your **LLM backend** and **model**, tick **Weekly Summary** and/or **Literature Review**.
4. Click **Generate** — watch progress stream, then read the result and preview/download the PDF and `.tex`.
5. Past runs live in the **Archive** sidebar on the right; click any to reload it.

## LLM backends

The backend is chosen at runtime from the **LLM backend** dropdown, which is
populated live from `GET /api/providers`. Every backend serves open-source models
and is free to use.

| Backend | Type | How to enable |
|---------|------|---------------|
| **Ollama** | Local (default) | Runs on your machine; pull models with `ollama pull`. No key, nothing leaves your laptop. |
| Hugging Face | Cloud | `HF_TOKEN` — https://huggingface.co/settings/tokens |
| OpenRouter | Cloud | `OPENROUTER_API_KEY` — https://openrouter.ai/keys (free `:free` model variants) |
| Groq | Cloud | `GROQ_API_KEY` — https://console.groq.com/keys |
| Cerebras | Cloud | `CEREBRAS_API_KEY` — https://cloud.cerebras.ai |
| Together AI | Cloud | `TOGETHER_API_KEY` — https://api.together.xyz/settings/api-keys |

Cloud backends are always listed in the dropdown but stay disabled (with an
inline setup hint) until their key is present in `backend/.env`; restart the
backend after adding a key. They send only **public arxiv abstract text** and are
strictly opt-in — the default Ollama path keeps everything local.

All cloud backends speak the OpenAI chat-completions protocol through one
`OpenAICompatProvider` base class (`backend/app/llm/openai_compat.py`); adding a
new provider is a few lines in `backend/app/llm/cloud.py`.

### Adding / changing models

- **Ollama:** `ollama pull <model>` (e.g. `qwen2.5:7b`, `llama3.2:3b`, `mistral`). The dropdown shows whatever `ollama list` reports.
- **Cloud backends:** edit the `catalog` list on the relevant class in `backend/app/llm/cloud.py`.

## Project layout

```
backend/
  app/
    main.py            FastAPI app + CORS + router mounting
    config.py          settings (.env): OLLAMA_HOST, HF_TOKEN, TECTONIC_BIN
    db.py / store.py   SQLite schema + CRUD
    arxiv_client.py    arxiv fetch (category + submittedDate query)
    categories.py      arxiv taxonomy
    llm/               base ABC + ollama + openai_compat (cloud base) + cloud + registry
    summarize.py       structured-JSON prompts (per-paper, weekly, review)
    latex.py           LaTeX-safe Jinja render + .bib + Tectonic compile
    routers/           meta, fetch, generate (SSE), archive
  templates/           weekly_summary.tex.j2, literature_review.tex.j2
  data/                arxiv.db + outputs/<run_id>/  (gitignored)
frontend/
  src/                 App, api, types + components (ControlPanel, PaperList,
                       GenerateProgress, OutputView, SummaryView, ArchiveSidebar)
docs/
  screenshot.png       UI screenshot (also used in slides)
  slides/              Reveal.js demo deck (index.html, pipeline animation)
dev.sh                 run backend + frontend together
```

## How it stays robust

The LLM is asked to return **structured JSON**, never raw LaTeX. Python renders
that JSON into LaTeX templates with a strict escaper for `& % $ # _ { } ~ ^ \`,
so stray characters in titles/abstracts can't break compilation or inject
control sequences. A `\nocite{*}` ensures every fetched paper appears in the
bibliography even if the model doesn't cite it.

## Local only

This is a personal tool meant to run on your own machine via the steps above —
it is not deployed to any server.

## Trend

[![Star History Chart](https://api.star-history.com/svg?repos=cyMichael/ArXiv-Summary&type=Date)](https://star-history.com/#cyMichael/ArXiv-Summary&Date)

## Citation

If you use this project in your research, please cite:

```bibtex
@misc{cui2026weeklyarxivsummary,
  author       = {Yi Cui},
  title        = {Weekly Arxiv Summary},
  year         = {2026},
  howpublished = {\url{https://github.com/cyMichael/ArXiv-Summary}},
}
```

## License

This project is licensed under the [MIT License](LICENSE).
