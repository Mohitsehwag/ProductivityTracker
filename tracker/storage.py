"""File storage: JSON as main store, CSV import/export (Phase 2)."""
import csv
import json
import os
import shutil
import tempfile
from typing import List

from .models import StorageError, Task, ValidationError

CSV_COLUMNS = ["id", "title", "category", "priority", "status", "due_date", "created_date",
               "completed_date", "estimated_minutes", "actual_minutes", "notes"]


class JsonStorage:
    def __init__(self, path: str = "data/tasks.json"):
        self.path = path

    def load(self) -> List[Task]:
        """Missing file -> empty list. Corrupt file -> StorageError (a backup copy is kept)."""
        if not os.path.exists(self.path):
            return []
        try:
            with open(self.path, "r", encoding="utf-8") as f:
                raw = json.load(f)
            if not isinstance(raw, list):
                raise ValueError("top-level JSON must be a list")
            return [Task.from_dict(r) for r in raw]
        except (json.JSONDecodeError, ValueError) as e:
            backup = self.path + ".corrupt"
            try:
                shutil.copy(self.path, backup)
            except OSError:
                backup = "(backup failed)"
            raise StorageError(f"Data file is damaged ({e}). A copy was saved to {backup}.")
        except OSError as e:
            raise StorageError(f"Cannot read {self.path}: {e}")

    def save(self, tasks: List[Task]) -> None:
        """Atomic write: temp file then replace, so a crash never leaves a half-written file."""
        folder = os.path.dirname(os.path.abspath(self.path))
        try:
            os.makedirs(folder, exist_ok=True)
            fd, tmp = tempfile.mkstemp(dir=folder, suffix=".tmp")
            with os.fdopen(fd, "w", encoding="utf-8") as f:
                json.dump([t.to_dict() for t in tasks], f, indent=2)
            os.replace(tmp, self.path)
        except OSError as e:
            raise StorageError(f"Cannot save to {self.path}: {e}")

    @staticmethod
    def export_csv(tasks: List[Task], csv_path: str) -> None:
        try:
            os.makedirs(os.path.dirname(os.path.abspath(csv_path)), exist_ok=True)
            with open(csv_path, "w", newline="", encoding="utf-8") as f:
                w = csv.DictWriter(f, fieldnames=CSV_COLUMNS)
                w.writeheader()
                for t in tasks:
                    w.writerow(t.to_dict())
        except OSError as e:
            raise StorageError(f"Cannot write CSV {csv_path}: {e}")

    @staticmethod
    def import_csv(csv_path: str) -> List[Task]:
        if not os.path.exists(csv_path):
            raise StorageError(f"CSV file not found: {csv_path}")
        tasks, bad = [], 0
        try:
            with open(csv_path, newline="", encoding="utf-8") as f:
                for row in csv.DictReader(f):
                    try:
                        tasks.append(Task.from_dict(row))
                    except ValidationError:
                        bad += 1
        except OSError as e:
            raise StorageError(f"Cannot read CSV {csv_path}: {e}")
        if bad:
            print(f"  (skipped {bad} invalid row(s) while importing)")
        return tasks
