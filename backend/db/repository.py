from __future__ import annotations

import json
from typing import Any

import aiosqlite

from .schema import DATABASE_PATH


from contextlib import asynccontextmanager
from collections.abc import AsyncIterator


@asynccontextmanager
async def _get_connection() -> AsyncIterator[aiosqlite.Connection]:
    async with aiosqlite.connect(DATABASE_PATH) as db:
        db.row_factory = aiosqlite.Row
        await db.execute("PRAGMA foreign_keys=ON")
        yield db


# ── Users ──────────────────────────────────────────────────────────────────────


async def ensure_user(user_id: str, display_name: str = "User") -> None:
    """Insert a user row if it doesn't exist yet."""
    async with _get_connection() as db:
        await db.execute(
            "INSERT OR IGNORE INTO users (user_id, display_name) VALUES (?, ?)",
            (user_id, display_name),
        )
        await db.commit()


# ── Goals ──────────────────────────────────────────────────────────────────────


async def create_goal(
    user_id: str,
    goal_name: str,
    goal_description: str | None = None,
    target_date: str | None = None,
) -> int:
    """Create a goal and return its ID."""
    async with _get_connection() as db:
        cursor = await db.execute(
            """INSERT INTO goals (user_id, goal_name, goal_description, target_date)
               VALUES (?, ?, ?, ?)""",
            (user_id, goal_name, goal_description, target_date),
        )
        await db.commit()
        return cursor.lastrowid  # type: ignore[return-value]


async def get_goals(user_id: str) -> list[dict[str, Any]]:
    """Return all goals for a user."""
    async with _get_connection() as db:
        cursor = await db.execute(
            "SELECT * FROM goals WHERE user_id = ? ORDER BY created_at DESC",
            (user_id,),
        )
        rows = await cursor.fetchall()
        return [dict(row) for row in rows]


# ── Habits ─────────────────────────────────────────────────────────────────────


async def create_habit(
    goal_id: int,
    habit_name: str,
    habit_description: str | None = None,
    frequency: str = "daily",
    duration_minutes: int | None = None,
    preferred_time_of_day: str | None = None,
) -> int:
    """Create a habit linked to a goal and return its ID."""
    async with _get_connection() as db:
        cursor = await db.execute(
            """INSERT INTO habits
               (goal_id, habit_name, habit_description, frequency,
                duration_minutes, preferred_time_of_day)
               VALUES (?, ?, ?, ?, ?, ?)""",
            (
                goal_id,
                habit_name,
                habit_description,
                frequency,
                duration_minutes,
                preferred_time_of_day,
            ),
        )
        await db.commit()
        return cursor.lastrowid  # type: ignore[return-value]


async def get_habits_for_goal(goal_id: int) -> list[dict[str, Any]]:
    """Return all habits linked to a goal."""
    async with _get_connection() as db:
        cursor = await db.execute(
            "SELECT * FROM habits WHERE goal_id = ? ORDER BY created_at",
            (goal_id,),
        )
        rows = await cursor.fetchall()
        return [dict(row) for row in rows]


async def get_all_active_habits(user_id: str) -> list[dict[str, Any]]:
    """Return all active habits for a user across all goals."""
    async with _get_connection() as db:
        cursor = await db.execute(
            """SELECT h.*, g.goal_name
               FROM habits h
               JOIN goals g ON h.goal_id = g.goal_id
               WHERE g.user_id = ? AND h.status = 'active' AND g.status = 'active'
               ORDER BY g.goal_name, h.habit_name""",
            (user_id,),
        )
        rows = await cursor.fetchall()
        return [dict(row) for row in rows]


async def update_habit_schedule(
    habit_id: int,
    new_duration_minutes: int | None = None,
    new_frequency: str | None = None,
) -> None:
    """Update the schedule for a habit."""
    updates: list[str] = []
    params: list[Any] = []

    if new_duration_minutes is not None:
        updates.append("duration_minutes = ?")
        params.append(new_duration_minutes)
    if new_frequency is not None:
        updates.append("frequency = ?")
        params.append(new_frequency)

    if not updates:
        return

    params.append(habit_id)
    async with _get_connection() as db:
        await db.execute(
            f"UPDATE habits SET {', '.join(updates)} WHERE habit_id = ?",
            params,
        )
        await db.commit()


# ── Check-ins ──────────────────────────────────────────────────────────────────


async def create_checkin(
    habit_id: int,
    completed: bool,
    duration_actual_minutes: int | None = None,
    difficulty_rating: int | None = None,
    notes: str | None = None,
) -> int:
    """Record a check-in for a habit and return its ID."""
    async with _get_connection() as db:
        cursor = await db.execute(
            """INSERT INTO check_ins
               (habit_id, completed, duration_actual_minutes, difficulty_rating, notes)
               VALUES (?, ?, ?, ?, ?)""",
            (habit_id, completed, duration_actual_minutes, difficulty_rating, notes),
        )
        await db.commit()
        return cursor.lastrowid  # type: ignore[return-value]


async def get_recent_checkins(
    habit_id: int, limit: int = 7
) -> list[dict[str, Any]]:
    """Return the most recent check-ins for a habit."""
    async with _get_connection() as db:
        cursor = await db.execute(
            """SELECT * FROM check_ins
               WHERE habit_id = ?
               ORDER BY created_at DESC
               LIMIT ?""",
            (habit_id, limit),
        )
        rows = await cursor.fetchall()
        return [dict(row) for row in rows]


# ── User Preferences ──────────────────────────────────────────────────────────


async def save_preferences(
    user_id: str,
    blocked_times: list[str] | None = None,
    preferred_schedule: str | None = None,
    likes: str | None = None,
    dislikes: str | None = None,
) -> None:
    """Upsert user preferences."""
    blocked_times_json = json.dumps(blocked_times) if blocked_times else None

    async with _get_connection() as db:
        await db.execute(
            """INSERT INTO user_preferences
               (user_id, blocked_times, preferred_schedule, likes, dislikes)
               VALUES (?, ?, ?, ?, ?)
               ON CONFLICT(user_id) DO UPDATE SET
                   blocked_times = excluded.blocked_times,
                   preferred_schedule = excluded.preferred_schedule,
                   likes = excluded.likes,
                   dislikes = excluded.dislikes,
                   updated_at = datetime('now')""",
            (user_id, blocked_times_json, preferred_schedule, likes, dislikes),
        )
        await db.commit()


async def get_preferences(user_id: str) -> dict[str, Any] | None:
    """Return user preferences or None if not set."""
    async with _get_connection() as db:
        cursor = await db.execute(
            "SELECT * FROM user_preferences WHERE user_id = ?",
            (user_id,),
        )
        row = await cursor.fetchone()
        if row is None:
            return None
        result = dict(row)
        if result.get("blocked_times"):
            result["blocked_times"] = json.loads(result["blocked_times"])
        return result
