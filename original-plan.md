# Habit Helper - Voice Agent Implementation Plan

## Context

Build a voice-based habit/goal tracking application using LiveKit. Users interact with a voice agent through two flows: (1) goal identification — conversational goal-setting broken into habits with Google Calendar scheduling, and (2) check-in — reviewing compliance and adjusting difficulty. The app uses a Vite+React frontend and a Python backend with OpenAI's Realtime API for speech-to-speech.

## Directory Structure

```
habit-helper/
├── .env.example
├── .gitignore
├── README.md
├── backend/
│   ├── .python-version
│   ├── pyproject.toml
│   ├── agent.py                     # LiveKit agent entrypoint
│   ├── token_server.py              # FastAPI token endpoint
│   ├── db/
│   │   ├── __init__.py
│   │   ├── schema.py                # SQLite schema + init
│   │   └── repository.py            # All CRUD operations
│   ├── agents/
│   │   ├── __init__.py
│   │   ├── goal_agent.py            # Goal identification Agent + tools
│   │   └── checkin_agent.py         # Check-in Agent + tools
│   └── calendar_integration/
│       ├── __init__.py
│       └── google_calendar.py       # Google Calendar API wrapper
├── frontend/
│   ├── package.json
│   ├── tsconfig.json
│   ├── vite.config.ts
│   ├── index.html
│   └── src/
│       ├── main.tsx
│       ├── App.tsx
│       ├── components/
│       │   ├── FlowSelector.tsx     # Choose goal-setting or check-in
│       │   ├── VoiceSession.tsx     # LiveKit voice UI
│       │   └── ConnectionStatus.tsx # Agent state display
│       └── styles/
│           └── index.css
└── data/                            # SQLite DB (gitignored)
```

## Backend

### Dependencies (`backend/pyproject.toml`)

```toml
dependencies = [
    "livekit-agents[openai,silero,turn-detector]~=1.3",
    "livekit-api>=1.0",
    "fastapi>=0.115",
    "uvicorn>=0.34",
    "python-dotenv>=1.0",
    "google-api-python-client>=2.160",
    "google-auth-httplib2>=0.2",
    "google-auth-oauthlib>=1.2",
    "aiosqlite>=0.21",
]
```

### Agent Entrypoint (`backend/agent.py`)

- Uses `@agents.cli.run_app()` with `WorkerOptions`
- Reads room metadata to determine flow type (`goal_identification` or `check_in`)
- Creates `AgentSession` with `openai.realtime.RealtimeModel(voice="coral")`
- Dispatches to `GoalIdentificationAgent` or `CheckInAgent`
- Calls `session.generate_reply()` with a flow-specific greeting
- Run with: `uv run agent.py dev`

### Token Server (`backend/token_server.py`)

- FastAPI app with single `POST /api/token` endpoint
- Accepts `participant_name` and `flow_type`
- Generates a LiveKit access token with room grants
- Embeds `flow_type` in room configuration metadata so the agent knows which flow to run
- Run with: `uvicorn token_server:token_server_app --port 8080`

### SQLite Schema (`backend/db/schema.py`)

Five tables:
- **users** — `user_id` (TEXT PK), `display_name`, `created_at`
- **goals** — `goal_id` (AUTO PK), `user_id` FK, `goal_name`, `goal_description`, `target_date`, `status`
- **habits** — `habit_id` (AUTO PK), `goal_id` FK, `habit_name`, `habit_description`, `frequency`, `duration_minutes`, `preferred_time_of_day`, `status`
- **check_ins** — `checkin_id` (AUTO PK), `habit_id` FK, `completed`, `duration_actual_minutes`, `difficulty_rating` (1-5), `notes`
- **user_preferences** — `user_id` (UNIQUE), `blocked_times` (JSON), `preferred_schedule`, `likes`, `dislikes`

For MVP, all data keyed to `"default_user"`.

### Repository (`backend/db/repository.py`)

Async CRUD using `aiosqlite`. Key methods:
- `create_goal()`, `get_goals()`, `create_habit()`, `get_habits_for_goal()`
- `save_preferences()` (UPSERT), `get_preferences()`
- `create_checkin()`, `get_recent_checkins()`, `update_habit_schedule()`

### Goal Identification Agent (`backend/agents/goal_agent.py`)

Agent with instructions for the conversational flow: ask about goal → clarify → break into habits → understand schedule preferences → check calendar → propose and create events.

`@function_tool` methods:
- `save_goal(goal_name, goal_description, target_date)`
- `save_habit(goal_id, habit_name, habit_description, frequency, duration_minutes, preferred_time_of_day)`
- `get_goals()`
- `save_user_preferences(blocked_times, preferred_schedule, likes, dislikes)`
- `get_user_preferences()`
- `get_calendar_events(start_date, end_date)`
- `create_calendar_events(habit_id, events_json)`

### Check-In Agent (`backend/agents/checkin_agent.py`)

Agent with instructions: retrieve goals/habits → ask about each habit's completion → rate difficulty → adjust schedule if needed.

`@function_tool` methods:
- `get_goals()`, `get_habits_for_goal(goal_id)`
- `get_recent_checkins(habit_id, limit)`
- `record_check_in(habit_id, completed, duration_actual_minutes, difficulty_rating, notes)`
- `adjust_habit_schedule(habit_id, new_duration_minutes, new_frequency, adjustment_reason)`

### Google Calendar (`backend/calendar_integration/google_calendar.py`)

- OAuth 2.0 with `credentials.json` (from Google Cloud Console) and `token.json` (cached)
- `list_events(start_date, end_date)` — fetch events in range
- `create_events_batch(events_json)` — create multiple events
- Scope: `https://www.googleapis.com/auth/calendar`

## Frontend

### Dependencies

`@livekit/components-react`, `@livekit/components-styles`, `livekit-client`, React 19, TypeScript

### Components

- **`App.tsx`** — State machine: flow selection → token fetch → voice session. Manages `selectedFlow` and `sessionConfig` state.
- **`FlowSelector.tsx`** — Two buttons: "Set New Goals" and "Check In on Habits". Calls `POST /api/token` on selection.
- **`VoiceSession.tsx`** — Wraps `LiveKitRoom` with `useVoiceAssistant` hook. Shows `BarVisualizer` for audio, `VoiceAssistantControlBar` for controls, `DisconnectButton` to end session.
- **`ConnectionStatus.tsx`** — Displays agent state (listening, thinking, speaking) with status indicator.

### Vite Config

Proxy `/api` to `http://localhost:8080` so frontend avoids CORS in dev.

## Configuration

### `.env.example`

```bash
LIVEKIT_URL=wss://your-project.livekit.cloud
LIVEKIT_API_KEY=your_api_key
LIVEKIT_API_SECRET=your_api_secret
OPENAI_API_KEY=sk-your-openai-api-key
```

Google Calendar uses `backend/credentials.json` file (not env vars).

## Implementation Order

### Phase 1: Scaffolding
1. Create `backend/` and `frontend/` directories, move/replace root files
2. Set up `backend/pyproject.toml` with dependencies, `.python-version`
3. Scaffold frontend with `pnpm create vite frontend --template react-ts`, install LiveKit packages
4. Create `.env.example`, `.gitignore`

### Phase 2: Database Layer
5. Implement `backend/db/schema.py` — schema creation
6. Implement `backend/db/repository.py` — all CRUD operations

### Phase 3: Token Server
7. Implement `backend/token_server.py` — FastAPI token endpoint

### Phase 4: Minimal Agent (no tools)
8. Implement `backend/agent.py` with a bare `Agent(instructions="...")` — prove voice pipeline works end-to-end

### Phase 5: Frontend
9. Build `FlowSelector.tsx`, `VoiceSession.tsx`, `ConnectionStatus.tsx`, `App.tsx`
10. Test: select flow → connect → voice conversation works

### Phase 6: Goal Agent with Tools
11. Implement `backend/agents/goal_agent.py` with all function tools
12. Wire into `agent.py` — test full goal-setting conversation

### Phase 7: Google Calendar
13. Implement `backend/calendar_integration/google_calendar.py`
14. Add calendar tools to goal agent — test event creation

### Phase 8: Check-In Agent
15. Implement `backend/agents/checkin_agent.py` with tools
16. Wire into `agent.py` flow dispatch — test check-in conversation

### Phase 9: Polish
17. Error handling in tools, replace `"default_user"` with participant identity
18. Wrap synchronous Google API calls in `asyncio.to_thread()`

## Verification

1. **Backend agent**: `cd backend && uv run agent.py dev` — should connect to LiveKit and wait for sessions
2. **Token server**: `cd backend && uvicorn token_server:token_server_app --port 8080` — `curl -X POST http://localhost:8080/api/token -H 'Content-Type: application/json' -d '{"participant_name":"test","flow_type":"goal_identification"}'` should return a token
3. **Frontend**: `cd frontend && pnpm dev` — opens at localhost:5173, flow selector renders
4. **End-to-end**: Select "Set New Goals" → voice session connects → agent greets user → can have a conversation about goals → goals saved to SQLite → calendar events created
5. **Check-in flow**: Select "Check In" → agent retrieves existing goals/habits → asks about compliance → records check-in → suggests adjustments
