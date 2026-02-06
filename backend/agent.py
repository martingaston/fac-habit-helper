from __future__ import annotations

import json
import logging

from dotenv import load_dotenv
from livekit import agents
from livekit.agents import AgentSession, Agent
from livekit.plugins import openai

from agents.goal_agent import GoalIdentificationAgent
from agents.checkin_agent import CheckInAgent
from db.schema import initialize_database

load_dotenv()

logger = logging.getLogger("habit-helper")


async def entrypoint(ctx: agents.JobContext) -> None:
    await ctx.connect()
    await initialize_database()

    participant = await ctx.wait_for_participant()
    participant_metadata: dict = {}
    if participant.metadata:
        participant_metadata = json.loads(participant.metadata)

    flow_type: str = participant_metadata.get("flow_type", "goal_identification")
    user_identity: str = participant.identity or "default_user"

    if flow_type == "check_in":
        agent_instance: Agent = CheckInAgent(user_id=user_identity)
        greeting_instructions = (
            "Greet the user warmly and let them know you're here to check in "
            "on their habits. Start by retrieving their goals and habits."
        )
    else:
        agent_instance = GoalIdentificationAgent(user_id=user_identity)
        greeting_instructions = (
            "Greet the user warmly and let them know you're here to help them "
            "set goals and build habits. Ask what they'd like to achieve."
        )

    session = AgentSession(
        llm=openai.realtime.RealtimeModel(voice="coral"),
    )

    await session.start(
        room=ctx.room,
        agent=agent_instance,
    )

    await session.generate_reply(instructions=greeting_instructions)


if __name__ == "__main__":
    agents.cli.run_app(agents.WorkerOptions(entrypoint_fnc=entrypoint))
