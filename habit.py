"""
habit.py
--------
Core OOP module: defines the Habit class and the EventLog class.

Design decisions:
  - Habit  : encapsulates all data and behaviour for a single habit.
  - EventLog: a lightweight append-only log of meaningful events
              (created, checked_off, deleted, streak_broken) attached
              to every Habit. This makes audit trails and analytics
              far richer than a bare list of timestamps.

Module responsibility: Habit data + behaviour ONLY.
All persistence is handled by storage.py.
All analytics are handled by analytics.py.
"""

from datetime import datetime, timedelta


# ---------------------------------------------------------------------------
# EventLog
# ---------------------------------------------------------------------------

class EventLog:
    """Append-only log of named events for one habit.

    Each entry is a dict:
        {
            "event"     : str,   # e.g. "created", "checked_off", "streak_broken"
            "timestamp" : str,   # ISO-8601
            "note"      : str    # optional human-readable detail
        }

    Keeping events separate from raw completion timestamps lets the
    analytics module answer questions like "how many times did this
    habit break?" without scanning completion lists.
    """

    # Recognised event types
    CREATED        = "created"
    CHECKED_OFF    = "checked_off"
    STREAK_BROKEN  = "streak_broken"
    DELETED        = "deleted"
    MODIFIED       = "modified"

    def __init__(self, entries: list = None):
        """Initialise the event log.

        Args:
            entries : Optional list of event dicts (used when loading from JSON).
        """
        self._entries: list[dict] = entries or []

    # ------------------------------------------------------------------
    # Public interface
    # ------------------------------------------------------------------

    def log(self, event: str, note: str = "") -> dict:
        """Append a new event entry.

        Args:
            event : One of the class-level constants (e.g. EventLog.CHECKED_OFF)
            note  : Optional extra detail

        Returns:
            The newly created entry dict.
        """
        entry = {
            "event":     event,
            "timestamp": datetime.now().isoformat(),
            "note":      note,
        }
        self._entries.append(entry)
        return entry

    def get_all(self) -> list[dict]:
        """Return a copy of all log entries (oldest first)."""
        return list(self._entries)

    def get_by_event(self, event: str) -> list[dict]:
        """Return only entries matching a specific event type.

        Args:
            event : Event type string to filter by

        Returns:
            List of matching entry dicts.
        """
        return [e for e in self._entries if e["event"] == event]

    def count(self, event: str) -> int:
        """Count how many times a specific event has occurred.

        Args:
            event : Event type string

        Returns:
            Integer count.
        """
        return len(self.get_by_event(event))

    # ------------------------------------------------------------------
    # Serialisation
    # ------------------------------------------------------------------

    def to_list(self) -> list[dict]:
        """Serialise to a plain list (for JSON storage)."""
        return list(self._entries)

    @classmethod
    def from_list(cls, entries: list) -> "EventLog":
        """Deserialise from a plain list (loaded from JSON)."""
        return cls(entries=entries)

    def __len__(self) -> int:
        return len(self._entries)

    def __repr__(self) -> str:
        return f"EventLog({len(self._entries)} entries)"


# ---------------------------------------------------------------------------
# Habit
# ---------------------------------------------------------------------------

class Habit:
    """Represents a single user-defined habit.

    Attributes:
        name        (str)      : Unique habit name, e.g. "Exercise"
        description (str)      : Short description of the habit
        periodicity (str)      : "daily" or "weekly"
        created_at  (str)      : ISO-8601 timestamp of creation
        completions (list[str]): Sorted list of ISO-8601 completion timestamps
        event_log   (EventLog) : Append-only log of habit lifecycle events
    """

    def __init__(self, name: str, description: str, periodicity: str,
                 created_at: str = None, completions: list = None,
                 event_log_entries: list = None):
        """Initialise a Habit and log its creation event.

        Args:
            name              : Habit name (must be non-empty)
            description       : What the habit involves
            periodicity       : "daily" or "weekly"
            created_at        : Optional ISO string; defaults to now
            completions       : Optional list of ISO completion strings
            event_log_entries : Optional list of raw event dicts (for loading)
        """
        if not name.strip():
            raise ValueError("Habit name cannot be empty.")
        if periodicity not in ("daily", "weekly"):
            raise ValueError("Periodicity must be 'daily' or 'weekly'.")

        self.name        = name.strip()
        self.description = description.strip()
        self.periodicity = periodicity
        self.created_at  = created_at or datetime.now().isoformat()
        self.completions: list[str] = sorted(completions or [])
        self.event_log   = EventLog.from_list(event_log_entries or [])

        # Only log "created" if this is a brand-new habit (no prior events)
        if not event_log_entries:
            self.event_log.log(
                EventLog.CREATED,
                note=f"periodicity={periodicity}"
            )

    # ------------------------------------------------------------------
    # Behaviour methods
    # ------------------------------------------------------------------

    def check_off(self) -> str:
        """Mark the habit as completed right now.

        Also checks whether the previous period was missed and logs a
        streak_broken event if so — giving the event log real diagnostic value.

        Returns:
            A confirmation message string.
        """
        # Detect a broken streak BEFORE adding today's completion
        if self.completions:
            was_broken = self._is_streak_broken()
            if was_broken:
                self.event_log.log(
                    EventLog.STREAK_BROKEN,
                    note=f"streak was {self.get_streak()} before check-off"
                )

        now = datetime.now().isoformat()
        self.completions.append(now)
        self.completions.sort()

        self.event_log.log(
            EventLog.CHECKED_OFF,
            note=f"total completions={len(self.completions)}"
        )
        return f"✅ '{self.name}' checked off at {now[:19]}."

    def get_streak(self) -> int:
        """Calculate the current streak (consecutive completed periods).

        A daily habit needs one completion per calendar day.
        A weekly habit needs one completion per ISO calendar week.

        Returns:
            Integer streak count (0 if no completions or streak is broken).
        """
        if not self.completions:
            return 0

        periods     = self._completion_periods()
        today_period = self._current_period()
        prev_period  = self._prev_period(today_period)

        # Streak must touch today or yesterday/last week
        if today_period not in periods and prev_period not in periods:
            return 0

        streak = 0
        period = today_period if today_period in periods else prev_period

        while period in periods:
            streak += 1
            period  = self._prev_period(period)

        return streak

    def get_longest_streak(self) -> int:
        """Return the longest streak ever recorded for this habit.

        Returns:
            Integer representing the maximum consecutive streak.
        """
        if not self.completions:
            return 0

        periods = sorted(self._completion_periods())
        if not periods:
            return 0

        longest = current = 1
        for i in range(1, len(periods)):
            if self._is_consecutive(periods[i - 1], periods[i]):
                current += 1
                longest  = max(longest, current)
            else:
                current  = 1

        return longest

    def get_times_broken(self) -> int:
        """Return how many times this habit's streak has been broken.

        Reads directly from the event log — O(n) scan of log entries.

        Returns:
            Integer count of streak_broken events.
        """
        return self.event_log.count(EventLog.STREAK_BROKEN)

    # ------------------------------------------------------------------
    # Serialisation
    # ------------------------------------------------------------------

    def to_dict(self) -> dict:
        """Serialise the habit to a plain dictionary (for JSON storage)."""
        return {
            "name":             self.name,
            "description":      self.description,
            "periodicity":      self.periodicity,
            "created_at":       self.created_at,
            "completions":      self.completions,
            "event_log":        self.event_log.to_list(),
        }

    @classmethod
    def from_dict(cls, data: dict) -> "Habit":
        """Deserialise a Habit from a dictionary (loaded from JSON)."""
        return cls(
            name=data["name"],
            description=data["description"],
            periodicity=data["periodicity"],
            created_at=data.get("created_at"),
            completions=data.get("completions", []),
            event_log_entries=data.get("event_log", []),
        )

    # ------------------------------------------------------------------
    # Private helpers
    # ------------------------------------------------------------------

    def _completion_periods(self) -> set:
        """Return unique period-keys that have at least one completion.

        Daily  → "YYYY-MM-DD"
        Weekly → "YYYY-WXX"
        """
        result = set()
        for ts in self.completions:
            dt = datetime.fromisoformat(ts)
            result.add(
                dt.strftime("%Y-%m-%d") if self.periodicity == "daily"
                else dt.strftime("%Y-W%W")
            )
        return result

    def _current_period(self) -> str:
        """Return the period key for today / this week."""
        now = datetime.now()
        return (now.strftime("%Y-%m-%d") if self.periodicity == "daily"
                else now.strftime("%Y-W%W"))

    def _prev_period(self, period: str) -> str:
        """Return the period key immediately before *period*."""
        if self.periodicity == "daily":
            dt = datetime.strptime(period, "%Y-%m-%d")
            return (dt - timedelta(days=1)).strftime("%Y-%m-%d")
        year, week = int(period[:4]), int(period[6:])
        dt = datetime.strptime(f"{year}-W{week:02d}-1", "%Y-W%W-%w")
        return (dt - timedelta(weeks=1)).strftime("%Y-W%W")

    def _is_consecutive(self, p1: str, p2: str) -> bool:
        """Return True if period p2 immediately follows p1."""
        return self._prev_period(p2) == p1

    def _is_streak_broken(self) -> bool:
        """Return True if the most recent completion was NOT in the last period."""
        if not self.completions:
            return False
        periods      = self._completion_periods()
        today_period = self._current_period()
        prev_period  = self._prev_period(today_period)
        return prev_period not in periods and today_period not in periods

    def __repr__(self) -> str:
        return (f"Habit(name={self.name!r}, periodicity={self.periodicity!r}, "
                f"streak={self.get_streak()}, events={len(self.event_log)})")
