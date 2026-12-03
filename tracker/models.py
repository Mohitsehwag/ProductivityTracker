"""Task model, constants, custom exceptions and input validation (Phase 1 + 2)."""
from dataclasses import dataclass, asdict, field
from datetime import date, datetime
from typing import Optional

CATEGORIES = ["Study", "Coding", "Project", "Personal", "Health", "Other"]
PRIORITIES = ["Low", "Medium", "High"]
STATUSES = ["Pending", "In Progress", "Completed"]
PRIORITY_WEIGHT = {"Low": 1, "Medium": 2, "High": 3}

MAX_TITLE_LEN = 80
MAX_MINUTES = 1440  # one full day is the upper boundary for a single task
DATE_FMT = "%Y-%m-%d"


class TrackerError(Exception):
    """Base class for all application errors."""


class ValidationError(TrackerError, ValueError):
    """Raised when user input breaks a rule."""


class TaskNotFoundError(TrackerError, KeyError):
    """Raised when a task id does not exist."""

    def __str__(self):
        return self.args[0] if self.args else "Task not found"


class StorageError(TrackerError):
    """Raised when the data file cannot be read or written."""


def _blank(v) -> bool:
    """True for None, '', 'None' and NaN (CSV / pandas leftovers)."""
    return v is None or v == "" or v == "None" or v != v


def parse_date(value, field_name: str = "date") -> str:
    """Return a normalised YYYY-MM-DD string or raise ValidationError."""
    if not isinstance(value, str) or not value.strip():
        raise ValidationError(f"{field_name} is required (format YYYY-MM-DD).")
    try:
        return datetime.strptime(value.strip(), DATE_FMT).strftime(DATE_FMT)
    except ValueError:
        raise ValidationError(f"{field_name} '{value}' is not a valid date (use YYYY-MM-DD).")


def validate_title(title) -> str:
    if not isinstance(title, str) or not title.strip():
        raise ValidationError("Title cannot be empty.")
    title = " ".join(title.split())
    if len(title) > MAX_TITLE_LEN:
        raise ValidationError(f"Title too long ({len(title)} > {MAX_TITLE_LEN} characters).")
    return title


def _choice(value, options, name) -> str:
    if not isinstance(value, str):
        raise ValidationError(f"{name} must be one of {options}.")
    for opt in options:
        if opt.lower() == value.strip().lower():
            return opt
    raise ValidationError(f"Invalid {name} '{value}'. Choose from: {', '.join(options)}.")


def validate_category(v): return _choice(v, CATEGORIES, "category")
def validate_priority(v): return _choice(v, PRIORITIES, "priority")
def validate_status(v): return _choice(v, STATUSES, "status")


def validate_minutes(value, name="minutes", allow_none=True) -> Optional[int]:
    if _blank(value) and allow_none:
        return None
    try:
        minutes = int(float(value))
    except (TypeError, ValueError):
        raise ValidationError(f"{name} must be a whole number.")
    if minutes <= 0 or minutes > MAX_MINUTES:
        raise ValidationError(f"{name} must be between 1 and {MAX_MINUTES}.")
    return minutes


@dataclass
class Task:
    id: int
    title: str
    category: str = "Other"
    priority: str = "Medium"
    status: str = "Pending"
    due_date: str = ""
    created_date: str = field(default_factory=lambda: date.today().strftime(DATE_FMT))
    completed_date: Optional[str] = None
    estimated_minutes: Optional[int] = None
    actual_minutes: Optional[int] = None
    notes: str = ""

    def to_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def from_dict(cls, d: dict) -> "Task":
        """Rebuild a task from stored data, re-validating every field."""
        try:
            return cls(
                id=int(d["id"]),
                title=validate_title(d["title"]),
                category=validate_category(d.get("category") or "Other"),
                priority=validate_priority(d.get("priority") or "Medium"),
                status=validate_status(d.get("status") or "Pending"),
                due_date=parse_date(d["due_date"], "due_date"),
                created_date=parse_date(d["created_date"], "created_date"),
                completed_date=None if _blank(d.get("completed_date"))
                else parse_date(d["completed_date"], "completed_date"),
                estimated_minutes=validate_minutes(d.get("estimated_minutes"), "estimated_minutes"),
                actual_minutes=validate_minutes(d.get("actual_minutes"), "actual_minutes"),
                notes="" if _blank(d.get("notes")) else str(d["notes"]),
            )
        except KeyError as e:
            raise ValidationError(f"Stored record is missing field {e}.")
        except (TypeError, ValueError) as e:
            if isinstance(e, ValidationError):
                raise
            raise ValidationError(f"Bad stored record: {e}")

    @property
    def is_overdue(self) -> bool:
        return self.status != "Completed" and self.due_date < date.today().strftime(DATE_FMT)
