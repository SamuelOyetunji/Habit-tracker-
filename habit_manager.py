"""
habit_manager.py
----------------
Business-logic module: manages the in-memory collection of Habit objects.

Responsibility: CRUD operations on habits.
Persistence is fully delegated to storage.py — this module never
touches the filesystem directly.

This separation means:
  - HabitManager can be unit-tested without disk I/O.
  - Swapping JSON for SQLite only requires changing storage.py.
"""

import storage
from habit import Habit, EventLog


class HabitManager:
    """Central manager for all habits.

    Coordinates between the CLI (or any future UI) and the storage layer.

    Attributes:
        filepath (str)  : Path passed to storage functions
        habits   (list) : In-memory list of Habit objects
    """

    def __init__(self, filepath: str = "habits.json"):
        """Initialise the manager and load (or seed) habits.

        Args:
            filepath : JSON data file path (created with seed data if absent)
        """
        self.filepath = filepath
        self.habits: list[Habit] = self._load_or_seed()

    # ------------------------------------------------------------------
    # CRUD
    # ------------------------------------------------------------------

    def add_habit(self, name: str, description: str, periodicity: str) -> Habit:
        """Create and store a new habit.

        Args:
            name        : Must be unique (case-insensitive)
            description : Short description
            periodicity : "daily" or "weekly"

        Returns:
            The newly created Habit object.

        Raises:
            ValueError if a habit with the same name already exists.
        """
        if self._find(name):
            raise ValueError(f"A habit named '{name}' already exists.")
        habit = Habit(name, description, periodicity)
        self.habits.append(habit)
        self._save()
        return habit

    def delete_habit(self, name: str) -> bool:
        """Remove a habit by name.

        Logs a DELETED event before removal so the event history is
        preserved in the saved file if desired.

        Args:
            name : Name of the habit to delete

        Returns:
            True if deleted, False if not found.
        """
        habit = self._find(name)
        if habit:
            habit.event_log.log(EventLog.DELETED, note="removed by user")
            self.habits.remove(habit)
            self._save()
            return True
        return False

    def get_habit(self, name: str) -> Habit | None:
        """Retrieve a single habit by name (case-insensitive).

        Returns:
            Habit or None.
        """
        return self._find(name)

    def get_all_habits(self) -> list[Habit]:
        """Return a shallow copy of the full habits list."""
        return list(self.habits)

    def check_off_habit(self, name: str) -> str:
        """Mark a habit as completed now.

        Args:
            name : Habit name

        Returns:
            Confirmation or error message.
        """
        habit = self._find(name)
        if not habit:
            return f"❌ Habit '{name}' not found."
        msg = habit.check_off()
        self._save()
        return msg

    def get_event_log(self, name: str) -> list[dict]:
        """Return the full event log for a specific habit.

        Args:
            name : Habit name

        Returns:
            List of event dicts, or empty list if not found.
        """
        habit = self._find(name)
        return habit.event_log.get_all() if habit else []

    # ------------------------------------------------------------------
    # Private helpers
    # ------------------------------------------------------------------

    def _load_or_seed(self) -> list[Habit]:
        """Load from disk; seed with predefined habits if file is absent."""
        habits = storage.load(self.filepath)
        if not habits:
            habits = storage.seed_predefined_habits()
            storage.save(self.filepath, habits)
        return habits

    def _save(self) -> None:
        """Persist current state to disk."""
        storage.save(self.filepath, self.habits)

    def _find(self, name: str) -> Habit | None:
        """Case-insensitive habit lookup."""
        for h in self.habits:
            if h.name.lower() == name.lower():
                return h
        return None

    def edit_habit(self, name: str, new_name: str = None,
                   new_description: str = None, new_periodicity: str = None):
        """Edit an existing habit's name, description, or periodicity.

        Only fields provided (non-None) are updated. Logs a MODIFIED event
        to the habit's event log for every change made.

        Args:
            name            : Current habit name to look up
            new_name        : Optional new name (must not conflict with existing)
            new_description : Optional new description
            new_periodicity : Optional new periodicity ("daily" or "weekly")

        Returns:
            The updated Habit object.

        Raises:
            ValueError if habit not found, new name already taken,
            or new periodicity is invalid.
        """
        habit = self._find(name)
        if not habit:
            raise ValueError(f"Habit '{name}' not found.")

        if new_name is not None:
            new_name = new_name.strip()
            if not new_name:
                raise ValueError("New name cannot be empty.")
            existing = self._find(new_name)
            if existing and existing is not habit:
                raise ValueError(f"A habit named '{new_name}' already exists.")
            habit.event_log.log(EventLog.MODIFIED,
                                note=f"name: '{habit.name}' -> '{new_name}'")
            habit.name = new_name

        if new_description is not None:
            habit.event_log.log(EventLog.MODIFIED, note="description updated")
            habit.description = new_description.strip()

        if new_periodicity is not None:
            if new_periodicity not in ("daily", "weekly"):
                raise ValueError("Periodicity must be 'daily' or 'weekly'.")
            habit.event_log.log(EventLog.MODIFIED,
                                note=f"periodicity: '{habit.periodicity}' -> '{new_periodicity}'")
            habit.periodicity = new_periodicity

        self._save()
        return habit
