# Habit Helper

Voice-based habit and goal tracking application powered by LiveKit and OpenAI's Realtime API.

## Features

- **Goal Setting** — Conversational goal identification broken into actionable habits
- **Check-In** — Review habit compliance and adjust difficulty
- **Google Calendar** — Schedule habits directly on your calendar
- **Voice-First** — Speech-to-speech interaction via OpenAI Realtime API

## Prerequisites

- Python 3.12+
- Node.js 18+
- [uv](https://docs.astral.sh/uv/) (Python package manager)
- [pnpm](https://pnpm.io/) (Node package manager)
- [LiveKit Cloud](https://cloud.livekit.io/) account (or self-hosted server)
- OpenAI API key with Realtime API access

## Setup

1. **Clone and configure environment:**
   ```bash
   cp .env.example .env
   # Edit .env with your LiveKit and OpenAI credentials
   ```

2. **Install backend dependencies:**
   ```bash
   cd backend
   uv sync
   ```

3. **Install frontend dependencies:**
   ```bash
   cd frontend
   pnpm install
   ```

4. **(Optional) Google Calendar:**
   - Create OAuth credentials in Google Cloud Console
   - Download `credentials.json` to `backend/credentials.json`
   - The first calendar operation will open a browser for OAuth consent

## Running

Start all three processes:

```bash
# Terminal 1: LiveKit Agent
cd backend && uv run agent.py dev

# Terminal 2: Token Server
cd backend && uv run uvicorn token_server:token_server_app --port 8080

# Terminal 3: Frontend
cd frontend && pnpm dev
```

Open http://localhost:5173 and choose a flow to start.

## Architecture

```
frontend/        React + Vite + LiveKit Components
backend/
  agent.py       LiveKit agent entrypoint
  token_server.py FastAPI token endpoint
  agents/        Goal and check-in agent implementations
  db/            SQLite schema and repository
  calendar_integration/  Google Calendar API wrapper
```
