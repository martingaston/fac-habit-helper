from __future__ import annotations

from typing import Any

from livekit.agents import Agent, RunContext, function_tool

from db import repository

CHECKIN_AGENT_INSTRUCTIONS = """\
You are a supportive habit coach conducting a check-in with the user. Your role is to \
review their progress on existing habits and help them adjust if needed.

Follow this conversational flow:
1. Start by retrieving the user's goals and habits.
2. Go through each active habit one by one.
3. For each habit, ask:
   - Did they complete it today (or in the relevant period)?
   - How long did it take?
   - How difficult was it on a scale of 1-5? (1=very easy, 5=very hard)
   - Any notes or thoughts about the habit?
4. If a habit is consistently too hard (ratings of 4-5), suggest reducing duration or frequency.
5. If a habit is consistently too easy (ratings of 1-2), suggest increasing the challenge.
6. Celebrate successes and be encouraging about missed habits.

Be warm, brief, and conversational. This is a voice conversation, so keep responses concise. \
Ask one question at a time.
"""


class CheckInAgent(Agent):
    def __init__(self, user_id: str = "default_user") -> None:
        super().__init__(instructions=CHECKIN_AGENT_INSTRUCTIONS)
        self._user_id = user_id

    @function_tool()
    async def get_goals(
        self,
        context: RunContext,
    ) -> list[dict[str, Any]]:
        """Retrieve all goals for the current user."""
        await repository.ensure_user(self._user_id)
        goals = await repository.get_goals(self._user_id)
        return goals if goals else [{"message": "No goals found. The user should set goals first."}]

    @function_tool()
    async def get_habits_for_goal(
        self,
        context: RunContext,
        goal_id: int,
    ) -> list[dict[str, Any]]:
        """Retrieve all habits linked to a specific goal.

        Args:
            goal_id: The ID of the goal to get habits for.
        """
        habits = await repository.get_habits_for_goal(goal_id)
        return habits if habits else [{"message": "No habits found for this goal."}]

    @function_tool()
    async def get_all_active_habits(
        self,
        context: RunContext,
    ) -> list[dict[str, Any]]:
        """Retrieve all active habits for the user across all goals."""
        habits = await repository.get_all_active_habits(self._user_id)
        return habits if habits else [{"message": "No active habits found."}]

    @function_tool()
    async def get_recent_checkins(
        self,
        context: RunContext,
        habit_id: int,
        limit: int = 7,
    ) -> list[dict[str, Any]]:
        """Retrieve recent check-in records for a habit.

        Args:
            habit_id: The habit to get check-ins for.
            limit: Maximum number of recent check-ins to return.
        """
        checkins = await repository.get_recent_checkins(habit_id, limit)
        return checkins if checkins else [{"message": "No check-ins recorded yet for this habit."}]

    @function_tool()
    async def record_check_in(
        self,
        context: RunContext,
        habit_id: int,
        completed: bool,
        duration_actual_minutes: int = 0,
        difficulty_rating: int = 3,
        notes: str = "",
    ) -> dict[str, Any]:
        """Record a check-in for a habit.

        Args:
            habit_id: The habit being checked in on.
            completed: Whether the user completed the habit.
            duration_actual_minutes: How many minutes the user actually spent.
            difficulty_rating: Difficulty on a scale of 1 (very easy) to 5 (very hard).
            notes: Any additional notes from the user.
        """
        checkin_id = await repository.create_checkin(
            habit_id=habit_id,
            completed=completed,
            duration_actual_minutes=duration_actual_minutes or None,
            difficulty_rating=difficulty_rating,
            notes=notes or None,
        )
        return {"status": "recorded", "checkin_id": checkin_id}

    @function_tool()
    async def adjust_habit_schedule(
        self,
        context: RunContext,
        habit_id: int,
        new_duration_minutes: int = 0,
        new_frequency: str = "",
        adjustment_reason: str = "",
    ) -> dict[str, Any]:
        """Adjust the schedule for a habit based on check-in feedback.

        Args:
            habit_id: The habit to adjust.
            new_duration_minutes: New duration in minutes. Pass 0 to keep current.
            new_frequency: New frequency like "daily", "3x/week", etc. Pass empty to keep current.
            adjustment_reason: Why the adjustment is being made.
        """
        await repository.update_habit_schedule(
            habit_id=habit_id,
            new_duration_minutes=new_duration_minutes or None,
            new_frequency=new_frequency or None,
        )
        return {
            "status": "adjusted",
            "habit_id": habit_id,
            "reason": adjustment_reason,
        }
