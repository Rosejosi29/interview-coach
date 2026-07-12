# Interview Prep Coach

A multi-agent AI interview coach built with the OpenAI Agents SDK, powered
by Claude via OpenRouter, with a Streamlit UI.

## Features

- Behavioral, technical, and system design interview practice
- Dynamically generated questions tailored to your resume/job description
- Pause, resume, and switch between interview sessions
- Progress tracking and weakness detection across sessions

## Setup

```bash
uv sync
```

Create a `.env` file in the project root:
OPENROUTER_API_KEY=sk-or-your-key-here
OPENROUTER_MODEL=anthropic/claude-sonnet-4.6

## Run locally

```bash
uv run streamlit run app.py
```

## Deploy

Deployed on [Streamlit Community Cloud](https://share.streamlit.io):

1. Push this repo to GitHub
2. Create a new app pointing at `app.py`
3. Add your secrets in **Advanced settings**:

```toml
OPENROUTER_API_KEY = "sk-or-your-key-here"
OPENROUTER_MODEL = "anthropic/claude-sonnet-4.6"
```

## Project structure
app.py               # Streamlit UI
coach_agents.py      # Triage agent + specialist agents
config.py            # OpenRouter setup for the Agents SDK
llm.py               # Model client + JSON generation helper
storage.py           # Per-user file storage
coach_tools/          # Agent tools (sessions, questions, scoring, parsing)