"""Phase 4 - valid, invalid and boundary tests.  Run:  python -m unittest -v"""
import json
import os
import tempfile
import unittest
from datetime import date, timedelta

import pandas as pd

from tracker import analysis
from tracker.manager import TaskManager, priority_score
from tracker.models import (MAX_MINUTES, MAX_TITLE_LEN, StorageError, TaskNotFoundError,
                            ValidationError)
from tracker.storage import JsonStorage


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.path = os.path.join(self.tmp.name, "tasks.json")
        self.mgr = TaskManager(JsonStorage(self.path))

    def tearDown(self):
        self.tmp.cleanup()

    def add(self, **kw):
        args = dict(title="Write report", category="Project", priority="High", due_date="2026-12-10")
        args.update(kw)
        return self.mgr.add(**args)


class TestValidInputs(Base):
    def test_add_and_persist(self):
        t = self.add()
        self.assertEqual(t.id, 1)
        reloaded = TaskManager(JsonStorage(self.path))
        self.assertEqual(reloaded.tasks[0].title, "Write report")

    def test_ids_increment_and_never_reused(self):
        a, b = self.add(), self.add(title="Second")
        self.mgr.delete(a.id)
        c = self.add(title="Third")
        self.assertEqual((a.id, b.id, c.id), (1, 2, 3))

    def test_case_insensitive_choices(self):
        t = self.add(category="coding", priority="LOW")
        self.assertEqual((t.category, t.priority), ("Coding", "Low"))

    def test_update_and_complete(self):
        t = self.add()
        self.mgr.update(t.id, status="In Progress", priority="Low")
        self.assertEqual(self.mgr.get(t.id).priority, "Low")
        self.mgr.complete(t.id, actual_minutes="50")
        done = self.mgr.get(t.id)
        self.assertEqual((done.status, done.actual_minutes), ("Completed", 50))
        self.assertIsNotNone(done.completed_date)

    def test_reopen_clears_completed_date(self):
        t = self.add()
        self.mgr.complete(t.id)
        self.mgr.update(t.id, status="Pending")
        self.assertIsNone(self.mgr.get(t.id).completed_date)

    def test_delete(self):
        t = self.add()
        self.mgr.delete(t.id)
        self.assertEqual(self.mgr.tasks, [])

    def test_search_filters(self):
        self.add(title="Python practice", category="Coding")
        self.add(title="Gym", category="Health", priority="Low")
        self.assertEqual(len(self.mgr.search("python")), 1)
        self.assertEqual(len(self.mgr.search(category="health")), 1)
        self.assertEqual(len(self.mgr.search(priority="High")), 1)
        self.assertEqual(self.mgr.search("nothing-matches"), [])

    def test_priority_rule(self):
        today = date(2026, 12, 3)
        soon = self.add(priority="Low", due_date="2026-12-04")
        far = self.add(priority="Low", due_date="2026-12-30")
        late = self.add(priority="Low", due_date="2026-12-01")
        self.assertEqual(priority_score(far, today), 10)
        self.assertEqual(priority_score(soon, today), 13)
        self.assertEqual(priority_score(late, today), 15)

    def test_csv_round_trip(self):
        self.add(); self.add(title="Another", estimated_minutes=30)
        csv_path = os.path.join(self.tmp.name, "t.csv")
        JsonStorage.export_csv(self.mgr.tasks, csv_path)
        back = JsonStorage.import_csv(csv_path)
        self.assertEqual([t.to_dict() for t in back], [t.to_dict() for t in self.mgr.tasks])


class TestInvalidInputs(Base):
    def test_empty_and_blank_title(self):
        for bad in ("", "   ", None):
            with self.assertRaises(ValidationError):
                self.add(title=bad)

    def test_bad_category_priority_status(self):
        with self.assertRaises(ValidationError): self.add(category="Gaming")
        with self.assertRaises(ValidationError): self.add(priority="Urgent")
        t = self.add()
        with self.assertRaises(ValidationError): self.mgr.update(t.id, status="Done-ish")

    def test_bad_dates(self):
        for bad in ("", "2026-02-30", "10/12/2026", "tomorrow", "2026-13-01"):
            with self.assertRaises(ValidationError, msg=bad):
                self.add(due_date=bad)

    def test_bad_minutes(self):
        for bad in ("abc", "-5", "0", "1.5x"):
            with self.assertRaises(ValidationError, msg=bad):
                self.add(estimated_minutes=bad)

    def test_unknown_id(self):
        with self.assertRaises(TaskNotFoundError): self.mgr.get(99)
        with self.assertRaises(ValidationError): self.mgr.get("abc")
        with self.assertRaises(TaskNotFoundError): self.mgr.delete(5)

    def test_update_unknown_field(self):
        t = self.add()
        with self.assertRaises(ValidationError): self.mgr.update(t.id, colour="red")

    def test_failed_update_changes_nothing(self):
        t = self.add()
        with self.assertRaises(ValidationError):
            self.mgr.update(t.id, title="New title", priority="Nope")
        self.assertEqual(self.mgr.get(t.id).title, "Write report")

    def test_complete_before_creation(self):
        t = self.add()
        with self.assertRaises(ValidationError):
            self.mgr.complete(t.id, completed_date="2000-01-01")


class TestBoundaries(Base):
    def test_title_length_limit(self):
        self.assertEqual(len(self.add(title="x" * MAX_TITLE_LEN).title), MAX_TITLE_LEN)
        with self.assertRaises(ValidationError):
            self.add(title="x" * (MAX_TITLE_LEN + 1))

    def test_minutes_limits(self):
        self.assertEqual(self.add(estimated_minutes=1).estimated_minutes, 1)
        self.assertEqual(self.add(estimated_minutes=MAX_MINUTES).estimated_minutes, MAX_MINUTES)
        with self.assertRaises(ValidationError): self.add(estimated_minutes=MAX_MINUTES + 1)

    def test_leap_day(self):
        self.assertEqual(self.add(due_date="2028-02-29").due_date, "2028-02-29")
        with self.assertRaises(ValidationError): self.add(due_date="2027-02-29")

    def test_due_today_and_whitespace_title(self):
        t = self.add(title="  spaced    out  ", due_date=date.today().isoformat())
        self.assertEqual(t.title, "spaced out")
        self.assertFalse(t.is_overdue)

    def test_empty_manager(self):
        self.assertEqual(self.mgr.search("x"), [])
        df = analysis.to_dataframe([])
        self.assertEqual(analysis.summary_metrics(df)["completion_rate_pct"], 0.0)
        self.assertEqual(analysis.generate_insights(df), ["No tasks yet - add some tasks to see insights."])


class TestStorageErrors(Base):
    def test_missing_file_is_empty(self):
        self.assertEqual(JsonStorage(os.path.join(self.tmp.name, "nope.json")).load(), [])

    def test_corrupt_json(self):
        with open(self.path, "w") as f: f.write("{not valid json")
        with self.assertRaises(StorageError): JsonStorage(self.path).load()
        self.assertTrue(os.path.exists(self.path + ".corrupt"))

    def test_wrong_structure(self):
        with open(self.path, "w") as f: json.dump({"a": 1}, f)
        with self.assertRaises(StorageError): JsonStorage(self.path).load()

    def test_record_missing_field(self):
        with open(self.path, "w") as f: json.dump([{"id": 1, "title": "x"}], f)
        with self.assertRaises(StorageError): JsonStorage(self.path).load()

    def test_csv_missing_file(self):
        with self.assertRaises(StorageError): JsonStorage.import_csv("/no/such/file.csv")

    def test_csv_bad_rows_skipped(self):
        p = os.path.join(self.tmp.name, "bad.csv")
        with open(p, "w") as f:
            f.write("id,title,category,priority,status,due_date,created_date,completed_date,"
                    "estimated_minutes,actual_minutes,notes\n"
                    "1,Good,Study,Low,Pending,2026-12-01,2026-11-30,,,,\n"
                    "2,,Study,Low,Pending,2026-12-01,2026-11-30,,,,\n"
                    "3,Bad date,Study,Low,Pending,31-12-2026,2026-11-30,,,,\n")
        self.assertEqual(len(JsonStorage.import_csv(p)), 1)

    def test_unwritable_location(self):
        s = JsonStorage("/proc/forbidden/tasks.json")
        with self.assertRaises(StorageError): s.save([])


class TestAnalysis(Base):
    def test_metrics(self):
        a = self.add(estimated_minutes=60, due_date="2026-12-10")
        self.add(title="Open one", due_date="2026-12-10")
        self.mgr.complete(a.id, actual_minutes=60)
        m = analysis.summary_metrics(analysis.to_dataframe(self.mgr.tasks), today=date(2026, 12, 3))
        self.assertEqual((m["total_tasks"], m["completed"], m["completion_rate_pct"]), (2, 1, 50.0))
        self.assertEqual(m["estimate_accuracy_pct"], 100.0)

    def test_daily_fills_gaps(self):
        a, b = self.add(), self.add(title="B")
        self.mgr.complete(a.id, completed_date=date.today().isoformat())
        self.mgr.tasks[1].created_date = (date.today() - timedelta(days=5)).isoformat()
        self.mgr.complete(b.id, completed_date=(date.today() - timedelta(days=3)).isoformat())
        s = analysis.daily_completions(analysis.to_dataframe(self.mgr.tasks))
        self.assertEqual(len(s), 4)
        self.assertEqual(int(s.sum()), 2)


if __name__ == "__main__":
    unittest.main(verbosity=2)
