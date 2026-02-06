from __future__ import annotations

import os
import uuid

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
import json

from livekit.api import AccessToken, VideoGrants
from pydantic import BaseModel

load_dotenv()

token_server_app = FastAPI(title="Habit Helper Token Server")

token_server_app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["POST"],
    allow_headers=["*"],
)


class TokenRequest(BaseModel):
    participant_name: str
    flow_type: str  # "goal_identification" or "check_in"


class TokenResponse(BaseModel):
    token: str
    url: str
    room_name: str


@token_server_app.post("/api/token", response_model=TokenResponse)
async def create_token(request: TokenRequest) -> TokenResponse:
    livekit_url = os.getenv("LIVEKIT_URL")
    api_key = os.getenv("LIVEKIT_API_KEY")
    api_secret = os.getenv("LIVEKIT_API_SECRET")

    if not all([livekit_url, api_key, api_secret]):
        raise HTTPException(
            status_code=500,
            detail="LiveKit credentials not configured",
        )

    if request.flow_type not in ("goal_identification", "check_in"):
        raise HTTPException(
            status_code=400,
            detail="flow_type must be 'goal_identification' or 'check_in'",
        )

    room_name = f"habit-helper-{uuid.uuid4().hex[:8]}"

    # Pass flow_type as participant metadata so the agent can read it
    participant_metadata = json.dumps({"flow_type": request.flow_type})

    access_token = (
        AccessToken(api_key, api_secret)
        .with_identity(request.participant_name)
        .with_name(request.participant_name)
        .with_metadata(participant_metadata)
        .with_grants(
            VideoGrants(
                room_join=True,
                room=room_name,
            )
        )
    )

    jwt_token = access_token.to_jwt()

    return TokenResponse(
        token=jwt_token,
        url=livekit_url,  # type: ignore[arg-type]
        room_name=room_name,
    )
