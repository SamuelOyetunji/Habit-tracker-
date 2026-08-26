# 🌱 Habit Tracker

A Python command-line application for building and maintaining positive habits.  
Built using **Object-Oriented Programming** (OOP) for core structure and **Functional Programming** (FP) for analytics.

---

## Features

- Create, edit, and delete daily or weekly habits
- Check off habit completions with automatic timestamping
- Automatic streak tracking (current and longest streak)
- Full event log per habit (created, checked off, streak broken, edited, deleted)
- Analytics module with functional programming (filter, map, sorted, lambda)
- 5 predefined habits with 4 weeks of sample data — ready on first launch
- All data persisted to a human-readable JSON file
- 47 unit tests covering all modules

---

## Project Structure

```
habit_tracker/
├── cli.py               # Entry point — command-line interface
├── habit.py             # Habit class + EventLog class (OOP core)
├── habit_manager.py     # CRUD business logic
├── storage.py           # JSON persistence + seed data
├── analytics.py         # Analytics functions (Functional Programming)
├── test_habit_tracker.py# Full unit test suite (47 tests)
├── README.md            # This file
└── .gitignore           # Excludes __pycache__, habits.json etc.
```

---

## Requirements

- Python 3.10 or later
- No external packages required — standard library only (`json`, `datetime`, `unittest`)

---

## Installation

1. Clone or download this repository:
   ```
   git clone https://github.com/<your-username>/habit-tracker.git
   cd habit-tracker
   ```

2. Confirm Python is installed:
   ```
   python --version
   ```
   You should see `Python 3.10.x` or higher.

That's it — no `pip install` needed.

---

## Running the App

```
python cli.py
```

On first launch, a `habits.json` file is created automatically with 5 predefined habits and 4 weeks of sample data. The main menu will appear:

```
----------------------------------------------------
         HABIT TRACKER  v2
----------------------------------------------------

Main Menu:
  1. Create a new habit
  2. Edit a habit
  3. Delete a habit
  4. Check off a habit
  5. View habits
  6. Analyse habits
  7. View event log for a habit
  8. Exit
```

---

## How to Use

### Create a habit
Select option `1`, then enter a name, description, and periodicity (`daily` or `weekly`).

### Edit a habit
Select option `2`, choose the habit, and press Enter to keep any field unchanged.

### Check off a habit
Select option `3` (check off) from the menu — the app logs a completion with a timestamp.

### View habits
Select option `5` — filter by All, Daily only, or Weekly only. The table shows current streak, longest streak, and total completions.

### Analyse habits
Select option `6` for the analytics sub-menu:

| Option | Description | FP Technique |
|--------|-------------|--------------|
| 1 | Full summary table | `map()` |
| 2 | Habit with longest all-time streak | `map()` + `max()` |
| 3 | Habits with broken streak | `filter()` |
| 4 | Habits ranked by current streak | `sorted()` + `lambda` |
| 5 | Habit spotlight (streak + detail) | `filter()` |
| 6 | Most broken habit | `map()` + `max()` |
| 7 | Full activity timeline | list comprehension + `sorted()` |

### View event log
Select option `7` to see a full audit trail for any habit (created, checked off, edited, streak broken).

---

## Running the Tests

```
python test_habit_tracker.py
```

Expected output:
```
Ran 47 tests in 0.0xxs

OK
```

### Test coverage

| Test Class | Tests | What Is Covered |
|---|---|---|
| TestEventLog | 4 | log(), count(), get_by_event(), serialisation |
| TestHabit | 11 | creation, check-off, streaks, event log, serialisation |
| TestStorage | 5 | save/load round-trip, missing file, seed data |
| TestHabitManager | 7 | CRUD, duplicates, event log, persistence |
| TestHabitEdit | 8 | edit name/description/periodicity, error cases, persistence |
| TestAnalytics | 12 | all 10 analytics functions, edge cases |

---

## Analytics Module — Required Functions

The four required analytics functions (per course specification) are:

```python
get_all_habits(habits)                    # Return list of all tracked habits
get_habits_by_periodicity(habits, period) # Return habits filtered by periodicity
get_longest_streak_all(habits)            # Return habit with longest ever streak
get_longest_streak_for(habits, name)      # Return longest streak for a given habit
```

All implemented in `analytics.py` using the functional programming paradigm.

---

## Data Storage

Habit data is saved to `habits.json` in the project folder after every create, edit, delete, or check-off action. The file is created automatically — no setup required.

Example structure:
```json
{
  "habits": [
    {
      "name": "Exercise",
      "description": "30 minutes of physical activity",
      "periodicity": "daily",
      "created_at": "2025-06-01T10:00:00",
      "completions": ["2025-06-01T08:00:00", "2025-06-02T08:00:00"],
      "event_log": [
        {"event": "created", "timestamp": "2025-06-01T10:00:00", "note": "periodicity=daily"},
        {"event": "checked_off", "timestamp": "2025-06-01T08:00:00", "note": "total completions=1"}
      ]
    }
  ]
}
```

---

## Predefined Habits

The app ships with 5 habits and 4 weeks of sample data:

| Habit | Periodicity | Notes |
|-------|-------------|-------|
| Exercise | Daily | 26/29 days — 3 intentional gaps |
| Drink Water | Daily | 26/29 days — 3 intentional gaps |
| Read Book | Daily | 26/29 days — 3 intentional gaps |
| Clean Room | Weekly | 5 consecutive weeks |
| Call Family | Weekly | 5 consecutive weeks |

---

## License

This project was created as part of an academic portfolio assignment.
