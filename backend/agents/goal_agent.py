from __future__ import annotations

import json
from typing import Any

from livekit.agents import Agent, RunContext, function_tool

from db import repository
from calendar_integration.google_calendar import (
    list_events,
    create_events_batch,
)

GOAL_AGENT_INSTRUCTIONS = """\
You are a supportive goal-setting and habit-building coach. Your role is to help \
the user identify meaningful goals and break them down into actionable daily habits.

Follow this conversational flow:
1. Ask the user what they'd like to achieve (their goal).
2. Clarify the goal: understand the timeline, motivation, and any constraints.
3. Break the goal into 2-4 concrete, measurable habits.
4. For each habit, determine frequency (daily, weekly, etc.), duration, and preferred time of day.
5. Ask about schedule preferences and blocked times.
6. Check the user's Google Calendar for conflicts.
7. Propose a schedule and create calendar events once the user confirms.

Be encouraging and conversational. Keep responses concise since this is a voice conversation. \
Ask one question at a time. Confirm details with the user before saving anything.

When using tools, briefly tell the user what you're doing (e.g., "Let me save that goal..." or \
"I'm checking your calendar...").
"""


class GoalIdentificationAgent(Agent):
    def __init__(self, user_id: str = "default_user") -> None:
        super().__init__(instructions=GOAL_AGENT_INSTRUCTIONS)
        self._user_id = user_id

    @function_tool()
    async def save_goal(
        self,
        context: RunContext,
        goal_name: str,
        goal_description: str,
        target_date: str = "",
    ) -> dict[str, Any]:
        """Save a new goal for the user.

        Args:
            goal_name: A short name for the goal.
            goal_description: A detailed description of what the user wants to achieve.
            target_date: Optional target completion date in YYYY-MM-DD format.
        """
        await repository.ensure_user(self._user_id)
        goal_id = await repository.create_goal(
            user_id=self._user_id,
            goal_name=goal_name,
            goal_description=goal_description,
            target_date=target_date or None,
        )
        return {"status": "saved", "goal_id": goal_id, "goal_name": goal_name}

    @function_tool()
    async def save_habit(
        self,
        context: RunContext,
        goal_id: int,
        habit_name: str,
        habit_description: str,
        frequency: str = "daily",
        duration_minutes: int = 30,
        preferred_time_of_day: str = "morning",
    ) -> dict[str, Any]:
        """Save a new habit linked to a goal.

        Args:
            goal_id: The ID of the goal this habit supports.
            habit_name: A short name for the habit.
            habit_description: What the habit involves.
            frequency: How often: daily, weekly, or a specific pattern like "Mon/Wed/Fri".
            duration_minutes: How long each session should be in minutes.
            preferred_time_of_day: When to schedule it: morning, afternoon, evening, or a specific time.
        """
        habit_id = await repository.create_habit(
            goal_id=goal_id,
            habit_name=habit_name,
            habit_description=habit_description,
            frequency=frequency,
            duration_minutes=duration_minutes,
            preferred_time_of_day=preferred_time_of_day,
        )
        return {"status": "saved", "habit_id": habit_id, "habit_name": habit_name}

    @function_tool()
    async def get_goals(
        self,
        context: RunContext,
    ) -> list[dict[str, Any]]:
        """Retrieve all goals for the current user."""
        await repository.ensure_user(self._user_id)
        goals = await repository.get_goals(self._user_id)
        return goals if goals else [{"message": "No goals found yet."}]

    @function_tool()
    async def save_user_preferences(
        self,
        context: RunContext,
        blocked_times: str = "[]",
        preferred_schedule: str = "",
        likes: str = "",
        dislikes: str = "",
    ) -> dict[str, Any]:
        """Save the user's scheduling preferences.

        Args:
            blocked_times: JSON array of blocked time ranges, e.g. '["Mon 9-5", "Tue 12-1"]'.
            preferred_schedule: General preference like "mornings" or "after work".
            likes: Activities or approaches the user enjoys.
            dislikes: Activities or approaches the user wants to avoid.
        """
        blocked_times_list = json.loads(blocked_times) if blocked_times else []
        await repository.save_preferences(
            user_id=self._user_id,
            blocked_times=blocked_times_list,
            preferred_schedule=preferred_schedule,
            likes=likes,
            dislikes=dislikes,
        )
        return {"status": "preferences_saved"}

    @function_tool()
    async def get_user_preferences(
        self,
        context: RunContext,
    ) -> dict[str, Any]:
        """Retrieve the user's scheduling preferences."""
        prefs = await repository.get_preferences(self._user_id)
        return prefs if prefs else {"message": "No preferences set yet."}

    @function_tool()
    async def get_calendar_events(
        self,
        context: RunContext,
        start_date: str,
        end_date: str,
    ) -> list[dict[str, Any]]:
        """Check the user's Google Calendar for existing events in a date range.

        Args:
            start_date: Start date in YYYY-MM-DD format.
            end_date: End date in YYYY-MM-DD format.
        """
        events = await list_events(start_date, end_date)
        return events if events else [{"message": "No events found in that range."}]

    @function_tool()
    async def create_calendar_events(
        self,
        context: RunContext,
        habit_id: int,
        events_json: str,
    ) -> dict[str, Any]:
        """Create Google Calendar events for a habit.

        Args:
            habit_id: The habit these events are for.
            events_json: JSON array of event objects, each with "summary", "start" (ISO datetime), "end" (ISO datetime), and optional "description".
        """
        events = json.loads(events_json)
        created_events = await create_events_batch(events)
        return {
            "status": "events_created",
            "habit_id": habit_id,
            "count": len(created_events),
        }
