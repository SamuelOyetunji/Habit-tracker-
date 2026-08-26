"""
storage.py
----------
Data persistence module for the Habit Tracker.

Responsibility: reading and writing habit data to/from a JSON file.
This module knows NOTHING about business logic — it only serialises
and deserialises Habit objects.

Keeping storage separate from HabitManager means:
  - Storage backend can be swapped (e.g. SQLite) without touching manager logic.
  - Unit tests can inject a fake storage path easily.
  - The separation satisfies the Single Responsibility Principle.

Future extension: replace load() / save() bodies with SQLite calls
and no other file needs to change.
"""

import json
import os
from datetime import datetime, timedelta
from habit import Habit, EventLog


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def load(filepath: str) -> list[Habit]:
    """Load habits from a JSON file.

    Args:
        filepath : Path to the JSON data file.

    Returns:
        List of Habit objects. Returns an empty list if the file is absent
        or contains no habits.
    """
    if not os.path.exists(filepath):
        return []

    with open(filepath, "r", encoding="utf-8") as f:
        data = json.load(f)

    return [Habit.from_dict(h) for h in data.get("habits", [])]


def save(filepath: str, habits: list[Habit]) -> None:
    """Persist a list of Habit objects to a JSON file.

    Args:
        filepath : Destination path (created or overwritten).
        habits   : List of Habit objects to serialise.
    """
    data = {"habits": [h.to_dict() for h in habits]}
    with open(filepath, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)


# ---------------------------------------------------------------------------
# Seed / dummy data
# ---------------------------------------------------------------------------

def seed_predefined_habits() -> list[Habit]:
    """Return 5 predefined Habit objects with 4 weeks of realistic test data.

    Used when no habits.json exists yet, giving new users something to
    explore immediately and providing dummy data for testing.

    Habit list:
        Exercise    (daily)  — 28-day history, 3 intentional gaps
        Drink Water (daily)  — 28-day history, 3 intentional gaps
        Read Book   (daily)  — 28-day history, 3 intentional gaps
        Clean Room  (weekly) — 5 consecutive weeks
        Call Family (weekly) — 5 consecutive weeks

    Returns:
        List of 5 seeded Habit objects.
    """
    today = datetime.now()
    habits: list[Habit] = []

    # ── Daily habits ────────────────────────────────────────────────────
    daily_defs = [
        ("Exercise",    "30 minutes of physical activity"),
        ("Drink Water", "Drink at least 8 glasses of water"),
        ("Read Book",   "Read for at least 20 minutes"),
    ]
    skip_days = {5, 12, 20}   # deliberate gaps to make streaks realistic

    for name, desc in daily_defs:
        completions = []
        for i in range(28, -1, -1):
            if i not in skip_days:
                dt = today - timedelta(days=i)
                completions.append(
                    dt.replace(hour=8, minute=0, second=0, microsecond=0).isoformat()
                )

        # Build event log entries matching the completions
        event_entries = [{"event": EventLog.CREATED,
                          "timestamp": (today - timedelta(days=30)).isoformat(),
                          "note": "periodicity=daily"}]
        for ts in completions:
            event_entries.append({"event": EventLog.CHECKED_OFF,
                                  "timestamp": ts,
                                  "note": "seeded"})

        habits.append(Habit(
            name=name,
            description=desc,
            periodicity="daily",
            created_at=(today - timedelta(days=30)).isoformat(),
            completions=completions,
            event_log_entries=event_entries,
        ))

    # ── Weekly habits ────────────────────────────────────────────────────
    weekly_defs = [
        ("Clean Room",  "Tidy and vacuum the room"),
        ("Call Family", "Check in with a family member"),
    ]

    for name, desc in weekly_defs:
        completions = []
        for w in range(4, -1, -1):
            dt     = today - timedelta(weeks=w)
            monday = dt - timedelta(days=dt.weekday())
            wed    = monday + timedelta(days=2)
            completions.append(
                wed.replace(hour=10, minute=0, second=0, microsecond=0).isoformat()
            )

        event_entries = [{"event": EventLog.CREATED,
                          "timestamp": (today - timedelta(days=30)).isoformat(),
                          "note": "periodicity=weekly"}]
        for ts in completions:
            event_entries.append({"event": EventLog.CHECKED_OFF,
                                  "timestamp": ts,
                                  "note": "seeded"})

        habits.append(Habit(
            name=name,
            description=desc,
            periodicity="weekly",
            created_at=(today - timedelta(days=30)).isoformat(),
            completions=completions,
            event_log_entries=event_entries,
        ))

    return habits
