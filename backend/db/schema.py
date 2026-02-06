import aiosqlite
from pathlib import Path

DATABASE_PATH = Path(__file__).resolve().parent.parent.parent / "data" / "habits.db"


async def initialize_database() -> None:
    """Create all tables if they don't already exist."""
    DATABASE_PATH.parent.mkdir(parents=True, exist_ok=True)

    async with aiosqlite.connect(DATABASE_PATH) as db:
        await db.execute("PRAGMA journal_mode=WAL")
        await db.execute("PRAGMA foreign_keys=ON")

        await db.execute("""
            CREATE TABLE IF NOT EXISTS users (
                user_id TEXT PRIMARY KEY,
                display_name TEXT NOT NULL,
                created_at TEXT NOT NULL DEFAULT (datetime('now'))
            )
        """)

        await db.execute("""
            CREATE TABLE IF NOT EXISTS goals (
                goal_id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id TEXT NOT NULL,
                goal_name TEXT NOT NULL,
                goal_description TEXT,
                target_date TEXT,
                status TEXT NOT NULL DEFAULT 'active',
                created_at TEXT NOT NULL DEFAULT (datetime('now')),
                FOREIGN KEY (user_id) REFERENCES users(user_id)
            )
        """)

        await db.execute("""
            CREATE TABLE IF NOT EXISTS habits (
                habit_id INTEGER PRIMARY KEY AUTOINCREMENT,
                goal_id INTEGER NOT NULL,
                habit_name TEXT NOT NULL,
                habit_description TEXT,
                frequency TEXT NOT NULL DEFAULT 'daily',
                duration_minutes INTEGER,
                preferred_time_of_day TEXT,
                status TEXT NOT NULL DEFAULT 'active',
                created_at TEXT NOT NULL DEFAULT (datetime('now')),
                FOREIGN KEY (goal_id) REFERENCES goals(goal_id)
            )
        """)

        await db.execute("""
            CREATE TABLE IF NOT EXISTS check_ins (
                checkin_id INTEGER PRIMARY KEY AUTOINCREMENT,
                habit_id INTEGER NOT NULL,
                completed BOOLEAN NOT NULL DEFAULT 0,
                duration_actual_minutes INTEGER,
                difficulty_rating INTEGER CHECK (difficulty_rating BETWEEN 1 AND 5),
                notes TEXT,
                created_at TEXT NOT NULL DEFAULT (datetime('now')),
                FOREIGN KEY (habit_id) REFERENCES habits(habit_id)
            )
        """)

        await db.execute("""
            CREATE TABLE IF NOT EXISTS user_preferences (
                user_id TEXT UNIQUE NOT NULL,
                blocked_times TEXT,
                preferred_schedule TEXT,
                likes TEXT,
                dislikes TEXT,
                updated_at TEXT NOT NULL DEFAULT (datetime('now')),
                FOREIGN KEY (user_id) REFERENCES users(user_id)
            )
        """)

        await db.commit()
