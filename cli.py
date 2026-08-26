"""
cli.py
------
Command-Line Interface — the application entry point.

Responsibility: user interaction ONLY.
All business logic lives in habit_manager.py and analytics.py.
All persistence lives in storage.py.

Run with:
    python cli.py
"""

from habit_manager import HabitManager
from habit import EventLog
import analytics

DIVIDER = "-" * 52


# ---------------------------------------------------------------------------
# Display helpers
# ---------------------------------------------------------------------------

def _header():
    print(DIVIDER)
    print("         HABIT TRACKER  v2")
    print(DIVIDER)


def _menu():
    print("\nMain Menu:")
    print("  1. Create a new habit")
    print("  2. Edit a habit")
    print("  3. Delete a habit")
    print("  4. Check off a habit")
    print("  5. View habits")
    print("  6. Analyse habits")
    print("  7. View event log for a habit")
    print("  8. Exit")
    print(DIVIDER)


def _list_habits(habits):
    """Print a formatted habits table."""
    if not habits:
        print("  (no habits to display)")
        return
    print(f"\n  {'Name':<20} {'Type':<10} {'Streak':>7} {'Best':>6} {'Total':>7}")
    print("  " + "-" * 54)
    for h in habits:
        print(f"  {h.name:<20} {h.periodicity:<10} "
              f"{h.get_streak():>7} {h.get_longest_streak():>6} "
              f"{len(h.completions):>7}")


# ---------------------------------------------------------------------------
# Handlers
# ---------------------------------------------------------------------------

def handle_create(manager: HabitManager):
    """Handle creating a new habit."""
    print(f"\n{DIVIDER}\n  CREATE NEW HABIT\n{DIVIDER}")
    name = input("  Name        : ").strip()
    if not name:
        print("  Name cannot be empty.")
        return
    desc = input("  Description : ").strip()
    while True:
        period = input("  Periodicity (daily/weekly): ").strip().lower()
        if period in ("daily", "weekly"):
            break
        print("  Please enter 'daily' or 'weekly'.")
    try:
        habit = manager.add_habit(name, desc, period)
        print(f"\n  '{habit.name}' created successfully!")
    except ValueError as e:
        print(f"\n  Error: {e}")


def handle_edit(manager: HabitManager):
    """Handle editing an existing habit."""
    print(f"\n{DIVIDER}\n  EDIT HABIT\n{DIVIDER}")
    habits = manager.get_all_habits()
    if not habits:
        print("  No habits to edit.")
        return

    for h in habits:
        print(f"    - {h.name}  ({h.periodicity})")

    name = input("\n  Habit to edit : ").strip()
    habit = manager.get_habit(name)
    if not habit:
        print(f"  Habit '{name}' not found.")
        return

    print(f"\n  Editing '{habit.name}' — press Enter to keep current value.")
    new_name = input(f"  New name        [{habit.name}]       : ").strip()
    new_desc = input(f"  New description [{habit.description}] : ").strip()
    new_per  = input(f"  New periodicity [{habit.periodicity}]  (daily/weekly): ").strip().lower()

    # Only pass fields that were actually changed
    try:
        manager.edit_habit(
            name,
            new_name        = new_name        or None,
            new_description = new_desc        or None,
            new_periodicity = new_per         or None,
        )
        print(f"\n  Habit updated successfully!")
    except ValueError as e:
        print(f"\n  Error: {e}")


def handle_delete(manager: HabitManager):
    """Handle deleting a habit."""
    print(f"\n{DIVIDER}\n  DELETE HABIT\n{DIVIDER}")
    habits = manager.get_all_habits()
    if not habits:
        print("  No habits to delete.")
        return
    for h in habits:
        print(f"    - {h.name}")
    name    = input("\n  Habit to delete  : ").strip()
    confirm = input(f"  Delete '{name}'? (yes/no): ").strip().lower()
    if confirm == "yes":
        print(f"  Deleted." if manager.delete_habit(name)
              else f"  Habit '{name}' not found.")
    else:
        print("  Deletion cancelled.")


def handle_checkoff(manager: HabitManager):
    """Handle checking off a habit."""
    print(f"\n{DIVIDER}\n  CHECK OFF HABIT\n{DIVIDER}")
    habits = manager.get_all_habits()
    if not habits:
        print("  No habits available.")
        return
    for h in habits:
        print(f"    - {h.name}  (current streak: {h.get_streak()})")
    name = input("\n  Habit to check off: ").strip()
    print(f"\n  {manager.check_off_habit(name)}")


def handle_view(manager: HabitManager):
    """Handle viewing habits with optional filter."""
    print(f"\n{DIVIDER}\n  VIEW HABITS\n{DIVIDER}")
    print("  (1) All   (2) Daily only   (3) Weekly only")
    choice = input("  Filter [1-3]: ").strip()
    all_h  = manager.get_all_habits()
    if choice == "2":
        habits = analytics.get_habits_by_periodicity(all_h, "daily")
        label  = "Daily Habits"
    elif choice == "3":
        habits = analytics.get_habits_by_periodicity(all_h, "weekly")
        label  = "Weekly Habits"
    else:
        habits = analytics.get_all_habits(all_h)
        label  = "All Habits"
    print(f"\n  {label}")
    _list_habits(habits)


def handle_analytics(manager: HabitManager):
    """Handle the analytics sub-menu."""
    print(f"\n{DIVIDER}\n  ANALYTICS\n{DIVIDER}")
    print("  1. Full summary table")
    print("  2. Habit with longest all-time streak")
    print("  3. Habits with broken streak (streak = 0)")
    print("  4. Habits ranked by current streak")
    print("  5. Habit spotlight (one habit in detail)")
    print("  6. Most broken habit")
    print("  7. Full activity timeline")
    print(DIVIDER)
    choice = input("  Choose [1-7]: ").strip()
    all_h  = manager.get_all_habits()

    if choice == "1":
        # Required analytics function 1: list all habits
        # Required analytics function 2: list by periodicity (shown in view menu)
        summary = analytics.get_habit_summary(all_h)
        print(f"\n  {'Name':<20} {'Type':<10} {'Cur':>5} {'Best':>5} "
              f"{'Total':>7} {'Broken':>7}")
        print("  " + "-" * 58)
        for r in summary:
            print(f"  {r['name']:<20} {r['periodicity']:<10} "
                  f"{r['current_streak']:>5} {r['longest_streak']:>5} "
                  f"{r['total_completions']:>7} {r['times_broken']:>7}")

    elif choice == "2":
        # Required analytics function 3: longest streak of all habits
        habit, streak = analytics.get_longest_streak_all(all_h)
        if habit:
            print(f"\n  Longest all-time streak: '{habit.name}' with {streak} period(s).")

    elif choice == "3":
        struggling = analytics.get_struggling_habits(all_h)
        if struggling:
            print("\n  Habits with broken or no streak:")
            for h in struggling:
                print(f"    - {h.name} ({h.periodicity})")
        else:
            print("\n  All habits have an active streak!")

    elif choice == "4":
        ranked = analytics.get_habits_sorted_by_streak(all_h)
        print("\n  Habits ranked by current streak:")
        for i, h in enumerate(ranked, 1):
            print(f"    {i}. {h.name:<22} streak: {h.get_streak()}")

    elif choice == "5":
        # Required analytics function 4: longest streak for a given habit
        name  = input("  Habit name: ").strip()
        habit = manager.get_habit(name)
        if habit:
            print(f"\n  {habit.name} ({habit.periodicity})")
            print(f"     Description    : {habit.description}")
            print(f"     Created        : {habit.created_at[:10]}")
            print(f"     Current streak : {habit.get_streak()}")
            print(f"     Longest streak : {habit.get_longest_streak()}")
            print(f"     Total check-offs: {len(habit.completions)}")
            print(f"     Times broken   : {habit.get_times_broken()}")
        else:
            print(f"  Habit '{name}' not found.")

    elif choice == "6":
        habit, count = analytics.get_most_broken_habit(all_h)
        if habit:
            print(f"\n  Most broken habit: '{habit.name}' — broken {count} time(s).")

    elif choice == "7":
        timeline = analytics.get_event_timeline(all_h)
        print(f"\n  Activity Timeline ({len(timeline)} events total)\n")
        for e in timeline[-20:]:
            print(f"  {e['timestamp'][:19]}  {e['habit_name']:<20}  {e['event']}")
        if len(timeline) > 20:
            print(f"\n  ... showing last 20 of {len(timeline)} total events.")
    else:
        print("  Invalid choice.")


def handle_event_log(manager: HabitManager):
    """Handle viewing the event log for a specific habit."""
    print(f"\n{DIVIDER}\n  EVENT LOG\n{DIVIDER}")
    name = input("  Habit name: ").strip()
    log  = manager.get_event_log(name)
    if not log:
        print(f"  No events found for '{name}'.")
        return
    print(f"\n  Event log for '{name}' ({len(log)} entries):\n")
    for e in log:
        note = f"  [{e['note']}]" if e.get("note") else ""
        print(f"  {e['timestamp'][:19]}  {e['event']:<16}{note}")


# ---------------------------------------------------------------------------
# Main loop
# ---------------------------------------------------------------------------

def main():
    """Application entry point — runs the CLI event loop."""
    manager = HabitManager()
    print("\n")
    _header()
    print("  Welcome! Your habits are loaded.\n")

    while True:
        _menu()
        choice = input("  Enter choice [1-8]: ").strip()
        if   choice == "1": handle_create(manager)
        elif choice == "2": handle_edit(manager)
        elif choice == "3": handle_delete(manager)
        elif choice == "4": handle_checkoff(manager)
        elif choice == "5": handle_view(manager)
        elif choice == "6": handle_analytics(manager)
        elif choice == "7": handle_event_log(manager)
        elif choice == "8":
            print("\n  Goodbye! Keep up your habits!\n")
            break
        else:
            print("  Please enter a number between 1 and 8.")


if __name__ == "__main__":
    main()
