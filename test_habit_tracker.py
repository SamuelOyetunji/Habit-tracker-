"""
test_habit_tracker.py
---------------------
Comprehensive unit test suite for Habit Tracker v2.
Covers: EventLog, Habit, storage, HabitManager, and analytics.

Run with:
    python test_habit_tracker.py

All tests are self-contained; temporary JSON files are cleaned up in tearDown.
"""

import os
import sys
import json
import unittest
from datetime import datetime, timedelta

sys.path.insert(0, os.path.dirname(__file__))

from habit import Habit, EventLog
from habit_manager import HabitManager
import storage
import analytics


# ---------------------------------------------------------------------------
# Helper
# ---------------------------------------------------------------------------

def _ts(days_ago: int = 0, hour: int = 9) -> str:
    """Return an ISO timestamp for N days ago at the given hour."""
    dt = datetime.now() - timedelta(days=days_ago)
    return dt.replace(hour=hour, minute=0, second=0, microsecond=0).isoformat()


TMP = "test_tmp_habits.json"


# ---------------------------------------------------------------------------
# EventLog tests
# ---------------------------------------------------------------------------

class TestEventLog(unittest.TestCase):

    def test_log_adds_entry(self):
        log = EventLog()
        log.log("created", note="test")
        self.assertEqual(len(log), 1)

    def test_get_by_event(self):
        log = EventLog()
        log.log(EventLog.CREATED)
        log.log(EventLog.CHECKED_OFF)
        log.log(EventLog.CHECKED_OFF)
        self.assertEqual(len(log.get_by_event(EventLog.CHECKED_OFF)), 2)

    def test_count(self):
        log = EventLog()
        for _ in range(5):
            log.log(EventLog.CHECKED_OFF)
        self.assertEqual(log.count(EventLog.CHECKED_OFF), 5)

    def test_serialisation_roundtrip(self):
        log = EventLog()
        log.log(EventLog.CREATED, note="init")
        log.log(EventLog.CHECKED_OFF)
        entries = log.to_list()
        log2 = EventLog.from_list(entries)
        self.assertEqual(len(log2), 2)
        self.assertEqual(log2.get_all()[0]["event"], EventLog.CREATED)


# ---------------------------------------------------------------------------
# Habit class tests
# ---------------------------------------------------------------------------

class TestHabit(unittest.TestCase):

    def test_creation_logs_created_event(self):
        h = Habit("Sleep", "8 hours", "daily")
        self.assertEqual(h.event_log.count(EventLog.CREATED), 1)

    def test_check_off_logs_event(self):
        h = Habit("Sleep", "8 hours", "daily")
        h.check_off()
        self.assertEqual(h.event_log.count(EventLog.CHECKED_OFF), 1)

    def test_invalid_periodicity(self):
        with self.assertRaises(ValueError):
            Habit("X", "Y", "monthly")

    def test_empty_name_raises(self):
        with self.assertRaises(ValueError):
            Habit("   ", "desc", "daily")

    def test_streak_consecutive_daily(self):
        h = Habit("W", "d", "daily", completions=[_ts(1), _ts(0)])
        self.assertEqual(h.get_streak(), 2)

    def test_streak_broken_daily(self):
        # Gap at day 3-4 means current streak is just today
        h = Habit("W", "d", "daily", completions=[_ts(5), _ts(4), _ts(0)])
        self.assertEqual(h.get_streak(), 1)

    def test_streak_no_completions(self):
        self.assertEqual(Habit("W", "d", "daily").get_streak(), 0)

    def test_longest_streak(self):
        # 7 consecutive days then a gap
        completions = [_ts(i) for i in range(6, -1, -1)] + [_ts(10), _ts(11)]
        h = Habit("W", "d", "daily", completions=completions)
        self.assertEqual(h.get_longest_streak(), 7)

    def test_get_times_broken(self):
        h = Habit("W", "d", "daily")
        # Manually log broken events
        h.event_log.log(EventLog.STREAK_BROKEN)
        h.event_log.log(EventLog.STREAK_BROKEN)
        self.assertEqual(h.get_times_broken(), 2)

    def test_serialisation_includes_event_log(self):
        h = Habit("Sleep", "8h", "daily")
        h.check_off()
        d  = h.to_dict()
        h2 = Habit.from_dict(d)
        self.assertEqual(len(h2.event_log), len(h.event_log))

    def test_from_dict_no_double_created_event(self):
        h = Habit("Sleep", "8h", "daily")
        d  = h.to_dict()
        h2 = Habit.from_dict(d)
        # Should NOT add a second "created" event on reload
        self.assertEqual(h2.event_log.count(EventLog.CREATED), 1)


# ---------------------------------------------------------------------------
# Storage tests
# ---------------------------------------------------------------------------

class TestStorage(unittest.TestCase):

    def tearDown(self):
        if os.path.exists(TMP):
            os.remove(TMP)

    def test_save_and_load_roundtrip(self):
        h = Habit("Meditate", "10 min", "daily", completions=[_ts(1), _ts(0)])
        storage.save(TMP, [h])
        loaded = storage.load(TMP)
        self.assertEqual(len(loaded), 1)
        self.assertEqual(loaded[0].name, "Meditate")
        self.assertEqual(len(loaded[0].completions), 2)

    def test_load_missing_file_returns_empty(self):
        result = storage.load("nonexistent_file.json")
        self.assertEqual(result, [])

    def test_seed_returns_five_habits(self):
        habits = storage.seed_predefined_habits()
        self.assertEqual(len(habits), 5)

    def test_seed_includes_daily_and_weekly(self):
        habits = storage.seed_predefined_habits()
        periods = {h.periodicity for h in habits}
        self.assertIn("daily",  periods)
        self.assertIn("weekly", periods)

    def test_seed_event_logs_populated(self):
        habits = storage.seed_predefined_habits()
        for h in habits:
            self.assertGreater(len(h.event_log), 0)


# ---------------------------------------------------------------------------
# HabitManager tests
# ---------------------------------------------------------------------------

class TestHabitManager(unittest.TestCase):

    def setUp(self):
        # Write a placeholder habit so the file is non-empty (avoids seeding)
        placeholder = Habit("_placeholder", "init", "daily")
        storage.save(TMP, [placeholder])
        self.manager = HabitManager(filepath=TMP)
        # Clear the placeholder so tests start with a clean slate
        self.manager.habits.clear()
        self.manager._save()

    def tearDown(self):
        if os.path.exists(TMP):
            os.remove(TMP)

    def test_add_habit(self):
        h = self.manager.add_habit("Run", "5km", "daily")
        self.assertEqual(h.name, "Run")
        self.assertEqual(len(self.manager.habits), 1)

    def test_duplicate_raises(self):
        self.manager.add_habit("Run", "5km", "daily")
        with self.assertRaises(ValueError):
            self.manager.add_habit("Run", "other", "weekly")

    def test_delete_habit(self):
        self.manager.add_habit("Run", "5km", "daily")
        self.assertTrue(self.manager.delete_habit("Run"))
        self.assertEqual(len(self.manager.habits), 0)

    def test_delete_nonexistent(self):
        self.assertFalse(self.manager.delete_habit("Ghost"))

    def test_check_off(self):
        self.manager.add_habit("Run", "5km", "daily")
        msg = self.manager.check_off_habit("Run")
        self.assertIn("Run", msg)

    def test_get_event_log(self):
        self.manager.add_habit("Run", "5km", "daily")
        self.manager.check_off_habit("Run")
        log = self.manager.get_event_log("Run")
        events = [e["event"] for e in log]
        self.assertIn(EventLog.CREATED, events)
        self.assertIn(EventLog.CHECKED_OFF, events)

    def test_persistence_across_instances(self):
        self.manager.add_habit("Yoga", "30 min", "daily")
        manager2 = HabitManager(filepath=TMP)
        self.assertEqual(len(manager2.habits), 1)
        self.assertEqual(manager2.habits[0].name, "Yoga")


# ---------------------------------------------------------------------------
# Analytics tests
# ---------------------------------------------------------------------------

class TestAnalytics(unittest.TestCase):

    def setUp(self):
        self.d1 = Habit("Exercise", "Run",   "daily",
                        completions=[_ts(i) for i in range(5, -1, -1)])
        self.d2 = Habit("Water",    "Drink", "daily",
                        completions=[_ts(i) for i in range(2, -1, -1)])
        self.w1 = Habit("Clean",    "Vacuum","weekly")
        self.all = [self.d1, self.d2, self.w1]

    def test_get_all_habits(self):
        self.assertEqual(len(analytics.get_all_habits(self.all)), 3)

    def test_filter_daily(self):
        result = analytics.get_habits_by_periodicity(self.all, "daily")
        self.assertEqual(len(result), 2)

    def test_filter_weekly(self):
        result = analytics.get_habits_by_periodicity(self.all, "weekly")
        self.assertEqual(len(result), 1)

    def test_longest_streak_all(self):
        habit, streak = analytics.get_longest_streak_all(self.all)
        self.assertEqual(habit.name, "Exercise")
        self.assertEqual(streak, 6)

    def test_longest_streak_for(self):
        self.assertEqual(analytics.get_longest_streak_for(self.all, "Exercise"), 6)

    def test_longest_streak_for_unknown(self):
        self.assertEqual(analytics.get_longest_streak_for(self.all, "Ghost"), 0)

    def test_sorted_by_streak(self):
        ranked  = analytics.get_habits_sorted_by_streak(self.all)
        streaks = [h.get_streak() for h in ranked]
        self.assertEqual(streaks, sorted(streaks, reverse=True))

    def test_struggling_habits(self):
        struggling = analytics.get_struggling_habits(self.all)
        self.assertIn("Clean", [h.name for h in struggling])

    def test_habit_summary_keys(self):
        summary = analytics.get_habit_summary(self.all)
        expected = {"name","periodicity","current_streak",
                    "longest_streak","total_completions","times_broken"}
        self.assertEqual(set(summary[0].keys()), expected)

    def test_get_most_broken_habit(self):
        self.d1.event_log.log(EventLog.STREAK_BROKEN)
        self.d1.event_log.log(EventLog.STREAK_BROKEN)
        self.d2.event_log.log(EventLog.STREAK_BROKEN)
        habit, count = analytics.get_most_broken_habit(self.all)
        self.assertEqual(habit.name, "Exercise")
        self.assertEqual(count, 2)

    def test_event_timeline_sorted(self):
        self.d1.check_off()
        self.d2.check_off()
        timeline = analytics.get_event_timeline(self.all)
        timestamps = [e["timestamp"] for e in timeline]
        self.assertEqual(timestamps, sorted(timestamps))

    def test_event_timeline_filter(self):
        self.d1.check_off()
        timeline = analytics.get_event_timeline(
            self.all, event_type=EventLog.CHECKED_OFF)
        self.assertTrue(all(e["event"] == EventLog.CHECKED_OFF
                            for e in timeline))


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    unittest.main(verbosity=2)


class TestHabitEdit(unittest.TestCase):
    """Tests for the edit_habit feature added in Phase 3."""

    def setUp(self):
        placeholder = Habit("_placeholder", "init", "daily")
        storage.save(TMP, [placeholder])
        self.manager = HabitManager(filepath=TMP)
        self.manager.habits.clear()
        self.manager._save()

    def tearDown(self):
        if os.path.exists(TMP):
            os.remove(TMP)

    def test_edit_name(self):
        self.manager.add_habit("Run", "5km", "daily")
        self.manager.edit_habit("Run", new_name="Jog")
        self.assertIsNone(self.manager.get_habit("Run"))
        self.assertIsNotNone(self.manager.get_habit("Jog"))

    def test_edit_description(self):
        self.manager.add_habit("Run", "5km", "daily")
        self.manager.edit_habit("Run", new_description="10km")
        habit = self.manager.get_habit("Run")
        self.assertEqual(habit.description, "10km")

    def test_edit_periodicity(self):
        self.manager.add_habit("Run", "5km", "daily")
        self.manager.edit_habit("Run", new_periodicity="weekly")
        habit = self.manager.get_habit("Run")
        self.assertEqual(habit.periodicity, "weekly")

    def test_edit_logs_modified_event(self):
        self.manager.add_habit("Run", "5km", "daily")
        self.manager.edit_habit("Run", new_description="Updated")
        log = self.manager.get_event_log("Run")
        events = [e["event"] for e in log]
        self.assertIn(EventLog.MODIFIED, events)

    def test_edit_nonexistent_raises(self):
        with self.assertRaises(ValueError):
            self.manager.edit_habit("Ghost", new_name="X")

    def test_edit_duplicate_name_raises(self):
        self.manager.add_habit("Run", "5km", "daily")
        self.manager.add_habit("Walk", "2km", "daily")
        with self.assertRaises(ValueError):
            self.manager.edit_habit("Run", new_name="Walk")

    def test_edit_invalid_periodicity_raises(self):
        self.manager.add_habit("Run", "5km", "daily")
        with self.assertRaises(ValueError):
            self.manager.edit_habit("Run", new_periodicity="monthly")

    def test_edit_persists_across_instances(self):
        self.manager.add_habit("Run", "5km", "daily")
        self.manager.edit_habit("Run", new_name="Jog")
        manager2 = HabitManager(filepath=TMP)
        self.assertIsNotNone(manager2.get_habit("Jog"))
        self.assertIsNone(manager2.get_habit("Run"))
