"""Business logic: add, update, delete, search, display (Phase 2)."""
from datetime import date
from typing import List, Optional

from .models import (DATE_FMT, PRIORITY_WEIGHT, Task, TaskNotFoundError, ValidationError,
                     parse_date, validate_category, validate_minutes, validate_priority,
                     validate_status, validate_title)
from .storage import JsonStorage

UPDATABLE = {"title", "category", "priority", "status", "due_date", "estimated_minutes",
             "actual_minutes", "notes"}


def priority_score(task: Task, today: Optional[date] = None) -> int:
    """Priority rule: weight x 10, +5 if overdue, +3 if due within 2 days (open tasks only)."""
    today = today or date.today()
    score = PRIORITY_WEIGHT[task.priority] * 10
    if task.status != "Completed":
        days_left = (date.fromisoformat(task.due_date) - today).days
        if days_left < 0:
            score += 5
        elif days_left <= 2:
            score += 3
    return score


class TaskManager:
    def __init__(self, storage: JsonStorage):
        self.storage = storage
        self.tasks: List[Task] = storage.load()

    def _next_id(self) -> int:
        return max((t.id for t in self.tasks), default=0) + 1

    def get(self, task_id) -> Task:
        try:
            task_id = int(task_id)
        except (TypeError, ValueError):
            raise ValidationError("Task id must be a number.")
        for t in self.tasks:
            if t.id == task_id:
                return t
        raise TaskNotFoundError(f"No task with id {task_id}.")

    def _save(self):
        self.storage.save(self.tasks)

    # ---- CRUD ---------------------------------------------------------
    def add(self, title, category="Other", priority="Medium", due_date="",
            estimated_minutes=None, notes="") -> Task:
        task = Task(
            id=self._next_id(),
            title=validate_title(title),
            category=validate_category(category),
            priority=validate_priority(priority),
            due_date=parse_date(due_date, "due_date"),
            estimated_minutes=validate_minutes(estimated_minutes, "estimated_minutes"),
            notes=str(notes or "").strip(),
        )
        self.tasks.append(task)
        self._save()
        return task

    def update(self, task_id, **changes) -> Task:
        task = self.get(task_id)
        unknown = set(changes) - UPDATABLE
        if unknown:
            raise ValidationError(f"Cannot update field(s): {', '.join(sorted(unknown))}.")
        clean = {}  # validate everything first, apply afterwards (all-or-nothing)
        for k, v in changes.items():
            if k == "title": clean[k] = validate_title(v)
            elif k == "category": clean[k] = validate_category(v)
            elif k == "priority": clean[k] = validate_priority(v)
            elif k == "status": clean[k] = validate_status(v)
            elif k == "due_date": clean[k] = parse_date(v, "due_date")
            elif k in ("estimated_minutes", "actual_minutes"): clean[k] = validate_minutes(v, k)
            elif k == "notes": clean[k] = str(v).strip()
        for k, v in clean.items():
            setattr(task, k, v)
        if clean.get("status") == "Completed" and not task.completed_date:
            task.completed_date = date.today().strftime(DATE_FMT)
        elif "status" in clean and clean["status"] != "Completed":
            task.completed_date = None
        self._save()
        return task

    def complete(self, task_id, actual_minutes=None, completed_date=None) -> Task:
        task = self.get(task_id)
        done = parse_date(completed_date, "completed_date") if completed_date \
            else date.today().strftime(DATE_FMT)
        if done < task.created_date:
            raise ValidationError("Completion date cannot be before the creation date.")
        minutes = validate_minutes(actual_minutes, "actual_minutes")
        task.status, task.completed_date = "Completed", done
        if minutes:
            task.actual_minutes = minutes
        self._save()
        return task

    def delete(self, task_id) -> Task:
        task = self.get(task_id)
        self.tasks.remove(task)
        self._save()
        return task

    # ---- search / display ---------------------------------------------
    def search(self, keyword="", category=None, priority=None, status=None) -> List[Task]:
        kw = (keyword or "").strip().lower()
        cat = validate_category(category) if category else None
        pri = validate_priority(priority) if priority else None
        sta = validate_status(status) if status else None
        return [t for t in self.tasks
                if (not kw or kw in t.title.lower() or kw in t.notes.lower())
                and (not cat or t.category == cat)
                and (not pri or t.priority == pri)
                and (not sta or t.status == sta)]

    def sorted_by_priority(self, tasks=None) -> List[Task]:
        tasks = self.tasks if tasks is None else tasks
        # open tasks first (highest score first), completed tasks last
        return sorted(tasks, key=lambda t: (t.status == "Completed", -priority_score(t), t.due_date))


def format_table(tasks: List[Task]) -> str:
    if not tasks:
        return "  (no tasks to show)"
    head = f"{'ID':>3}  {'Title':<32} {'Category':<9} {'Prio':<6} {'Status':<11} {'Due':<10}"
    lines = [head, "-" * len(head)]
    for t in tasks:
        flag = " !" if t.is_overdue else ""
        title = t.title if len(t.title) <= 32 else t.title[:29] + "..."
        lines.append(f"{t.id:>3}  {title:<32} {t.category:<9} {t.priority:<6} {t.status:<11} {t.due_date:<10}{flag}")
    return "\n".join(lines)
