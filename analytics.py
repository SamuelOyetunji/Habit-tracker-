"""
analytics.py
------------
Analytics module — Functional Programming layer.

All functions here are PURE:
  - They take data as arguments and return results.
  - They never modify any Habit object.
  - They have no side effects (no file I/O, no printing).

Functional techniques used:
  filter()  — select subsets of habits
  map()     — transform habit objects into values
  sorted()  — order without mutation
  lambda    — concise inline key/predicate functions
  max()     — aggregate with a key function

This module can be imported and used by any UI layer (CLI, web, GUI)
without modification.
"""

from habit import Habit, EventLog


# ---------------------------------------------------------------------------
# 1. Retrieval
# ---------------------------------------------------------------------------

def get_all_habits(habits: list[Habit]) -> list[Habit]:
    """Return a copy of the full habit list.

    Args:
        habits : Source list of Habit objects

    Returns:
        New list containing all habits.
    """
    return list(habits)


def get_habits_by_periodicity(habits: list[Habit], period: str) -> list[Habit]:
    """Filter habits by periodicity using filter() + lambda.

    Args:
        habits : Source list
        period : "daily" or "weekly"

    Returns:
        Filtered list of matching habits.
    """
    return list(filter(lambda h: h.periodicity == period, habits))


# ---------------------------------------------------------------------------
# 2. Streak analytics
# ---------------------------------------------------------------------------

def get_longest_streak_all(habits: list[Habit]) -> tuple:
    """Find the habit with the highest all-time longest streak.

    Uses map() to extract streak values, then max() for aggregation.

    Args:
        habits : Source list

    Returns:
        Tuple (Habit | None, int). Returns (None, 0) if list is empty.
    """
    if not habits:
        return None, 0
    streak_values = list(map(lambda h: h.get_longest_streak(), habits))
    max_streak    = max(streak_values)
    best_habit    = habits[streak_values.index(max_streak)]
    return best_habit, max_streak


def get_longest_streak_for(habits: list[Habit], name: str) -> int:
    """Return the all-time longest streak for a named habit.

    Args:
        habits : Source list
        name   : Habit name (case-insensitive)

    Returns:
        Longest streak int, or 0 if not found.
    """
    matches = list(filter(lambda h: h.name.lower() == name.lower(), habits))
    return matches[0].get_longest_streak() if matches else 0


def get_current_streak_for(habits: list[Habit], name: str) -> int:
    """Return the current streak for a named habit.

    Args:
        habits : Source list
        name   : Habit name (case-insensitive)

    Returns:
        Current streak int, or 0 if not found.
    """
    matches = list(filter(lambda h: h.name.lower() == name.lower(), habits))
    return matches[0].get_streak() if matches else 0


# ---------------------------------------------------------------------------
# 3. Sorting and ranking
# ---------------------------------------------------------------------------

def get_habits_sorted_by_streak(habits: list[Habit]) -> list[Habit]:
    """Return habits sorted descending by current streak.

    Uses sorted() with a key lambda — original list is never mutated.

    Args:
        habits : Source list

    Returns:
        New list sorted highest streak first.
    """
    return sorted(habits, key=lambda h: h.get_streak(), reverse=True)


def get_struggling_habits(habits: list[Habit]) -> list[Habit]:
    """Return habits whose current streak is 0 (broken or never started).

    Args:
        habits : Source list

    Returns:
        Filtered list of habits with streak == 0.
    """
    return list(filter(lambda h: h.get_streak() == 0, habits))


# ---------------------------------------------------------------------------
# 4. Summary / reporting
# ---------------------------------------------------------------------------

def get_habit_summary(habits: list[Habit]) -> list[dict]:
    """Build a summary record for every habit using map().

    Args:
        habits : Source list

    Returns:
        List of dicts with keys:
            name, periodicity, current_streak, longest_streak,
            total_completions, times_broken
    """
    return list(map(
        lambda h: {
            "name":              h.name,
            "periodicity":       h.periodicity,
            "current_streak":    h.get_streak(),
            "longest_streak":    h.get_longest_streak(),
            "total_completions": len(h.completions),
            "times_broken":      h.get_times_broken(),
        },
        habits
    ))


# ---------------------------------------------------------------------------
# 5. Event-log analytics
# ---------------------------------------------------------------------------

def get_most_broken_habit(habits: list[Habit]) -> tuple:
    """Find the habit whose streak has broken the most times.

    Reads directly from each habit's EventLog.

    Args:
        habits : Source list

    Returns:
        Tuple (Habit | None, int break_count).
    """
    if not habits:
        return None, 0
    broken_counts = list(map(lambda h: h.get_times_broken(), habits))
    max_breaks    = max(broken_counts)
    worst_habit   = habits[broken_counts.index(max_breaks)]
    return worst_habit, max_breaks


def get_event_timeline(habits: list[Habit], event_type: str = None) -> list[dict]:
    """Return a chronologically sorted list of events across all habits.

    Useful for building an activity feed or audit trail.

    Args:
        habits     : Source list
        event_type : Optional filter (e.g. EventLog.CHECKED_OFF)

    Returns:
        Sorted list of event dicts, each with an added "habit_name" key.
    """
    all_events = []
    for h in habits:
        entries = (h.event_log.get_by_event(event_type)
                   if event_type else h.event_log.get_all())
        for e in entries:
            enriched = dict(e)        # copy so we don't mutate the log
            enriched["habit_name"] = h.name
            all_events.append(enriched)

    return sorted(all_events, key=lambda e: e["timestamp"])
