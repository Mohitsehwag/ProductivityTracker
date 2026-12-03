"""Productivity Tracker - menu-driven console application.

Run:  python main.py
"""
import os
import sys

from tracker import analysis, charts
from tracker.manager import TaskManager, format_table
from tracker.models import (CATEGORIES, PRIORITIES, STATUSES, StorageError, TaskNotFoundError,
                            TrackerError, ValidationError)
from tracker.storage import JsonStorage

DATA_FILE = os.environ.get("TRACKER_DATA", os.path.join("data", "tasks.json"))
CSV_FILE = os.path.join("data", "tasks_export.csv")
CHART_DIR = os.path.join("outputs", "charts")

MENU = """
========== PRODUCTIVITY TRACKER ==========
 1. Add task              6. Search / filter
 2. View all (by priority) 7. Productivity summary
 3. Update task           8. Generate charts
 4. Mark task complete    9. Export to CSV / Import from CSV
 5. Delete task           0. Exit
==========================================="""


def ask(prompt: str, default: str = "") -> str:
    suffix = f" [{default}]" if default else ""
    value = input(f"{prompt}{suffix}: ").strip()
    if not sys.stdin.isatty():      # scripted run: echo the answer so output traces read naturally
        print(value)
    return value or default


def add_task(mgr):
    print(f"  Categories: {', '.join(CATEGORIES)}\n  Priorities: {', '.join(PRIORITIES)}")
    t = mgr.add(title=ask("Title"), category=ask("Category", "Other"), priority=ask("Priority", "Medium"),
                due_date=ask("Due date (YYYY-MM-DD)"), estimated_minutes=ask("Estimated minutes (optional)"),
                notes=ask("Notes (optional)"))
    print(f"  Added task #{t.id}: {t.title}")


def update_task(mgr):
    t = mgr.get(ask("Task id"))
    print(f"  Editing #{t.id} '{t.title}' (press Enter to keep a value)")
    changes = {}
    for field in ("title", "category", "priority", "status", "due_date", "estimated_minutes", "notes"):
        new = ask(f"  {field}", "")
        if new:
            changes[field] = new
    if not changes:
        print("  Nothing changed.")
        return
    mgr.update(t.id, **changes)
    print("  Task updated.")


def complete_task(mgr):
    t = mgr.complete(ask("Task id"), actual_minutes=ask("Actual minutes spent (optional)"))
    print(f"  Task #{t.id} marked complete on {t.completed_date}.")


def delete_task(mgr):
    t = mgr.get(ask("Task id"))
    if ask(f"  Delete '{t.title}'? (y/N)", "n").lower() == "y":
        mgr.delete(t.id)
        print("  Deleted.")
    else:
        print("  Cancelled.")


def search_tasks(mgr):
    res = mgr.search(ask("Keyword (optional)"), ask(f"Category ({'/'.join(CATEGORIES)}, optional)") or None,
                     ask("Priority (Low/Medium/High, optional)") or None,
                     ask(f"Status ({'/'.join(STATUSES)}, optional)") or None)
    print(f"\n  {len(res)} match(es):\n{format_table(mgr.sorted_by_priority(res))}")


def show_summary(mgr):
    print("\n" + analysis.format_summary(analysis.to_dataframe(mgr.tasks)))


def make_charts(mgr):
    for p in charts.generate_all(analysis.to_dataframe(mgr.tasks), CHART_DIR):
        print(f"  saved {p}")


def csv_menu(mgr):
    choice = ask("(E)xport or (I)mport", "E").lower()
    if choice.startswith("e"):
        JsonStorage.export_csv(mgr.tasks, CSV_FILE)
        print(f"  Exported {len(mgr.tasks)} tasks to {CSV_FILE}")
    elif choice.startswith("i"):
        tasks = JsonStorage.import_csv(ask("CSV path", CSV_FILE))
        if ask(f"  Replace current {len(mgr.tasks)} tasks with {len(tasks)} imported? (y/N)", "n").lower() == "y":
            mgr.tasks = tasks
            mgr.storage.save(tasks)
            print("  Import complete.")
    else:
        raise ValidationError("Please choose E or I.")


ACTIONS = {"1": add_task, "3": update_task, "4": complete_task, "5": delete_task,
           "6": search_tasks, "7": show_summary, "8": make_charts, "9": csv_menu}


def main() -> int:
    try:
        mgr = TaskManager(JsonStorage(DATA_FILE))
    except StorageError as e:
        print(f"Startup error: {e}")
        return 1
    while True:
        print(MENU)
        try:
            choice = ask("Choose an option")
            if choice == "0":
                print("Goodbye!")
                return 0
            if choice == "2":
                print(format_table(mgr.sorted_by_priority()))
            elif choice in ACTIONS:
                ACTIONS[choice](mgr)
            else:
                raise ValidationError("Please enter a number from 0 to 9.")
        except (ValidationError, TaskNotFoundError, StorageError) as e:
            print(f"  [!] {e}")            # expected, recoverable problems
        except TrackerError as e:
            print(f"  [!] Application error: {e}")
        except (EOFError, KeyboardInterrupt):
            print("\nInterrupted - data already saved. Goodbye!")
            return 0
        except Exception as e:               # last-resort safety net: never crash the menu
            print(f"  [!] Unexpected error ({type(e).__name__}): {e}")


if __name__ == "__main__":
    sys.exit(main())
