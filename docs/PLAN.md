# Phase 1 - Task Management Design and Planning

## 1. Problem statement
Students juggle study, coding, project and personal tasks but rarely measure how well they
finish them. This system records tasks, stores them permanently, and turns the history into
metrics and charts so the user can see *when* and *what* they complete.

## 2. Task-flow
```
 User -> Menu (main.py) -> TaskManager (validate + rules) -> JsonStorage (tasks.json)
                                   |                              |
                                   +--> Analysis (Pandas) --> Charts (Matplotlib) --> PNG files
                                   +--> CSV export / import
```
Life of a task: **Pending -> In Progress -> Completed** (completion stamps a date and optional
actual minutes; re-opening clears the date).

## 3. Task fields
| Field | Type | Rule |
|---|---|---|
| id | int | auto-increment, never reused |
| title | text | required, 1-80 chars, extra spaces collapsed |
| category | choice | Study, Coding, Project, Personal, Health, Other |
| priority | choice | Low, Medium, High |
| status | choice | Pending, In Progress, Completed |
| due_date | date | required, YYYY-MM-DD, must be a real calendar date |
| created_date | date | set automatically |
| completed_date | date/None | set on completion, must not precede created_date |
| estimated_minutes | int/None | 1-1440 |
| actual_minutes | int/None | 1-1440 |
| notes | text | optional |

## 4. Category logic
Six fixed categories keep analysis comparable (free text would create "study", "Studying", ...).
Input is case-insensitive and normalised, so `coding` is stored as `Coding`.

## 5. Priority rules
Base score: Low = 10, Medium = 20, High = 30.
Urgency bonus for open tasks: **+3** if due within 2 days, **+5** if overdue.
The task list shows open tasks first, highest score first (ties broken by earliest due date),
and completed tasks last. A Low task that is overdue (15) therefore still ranks below a High task
that is not urgent (30), but above an ordinary Low task (10).

## 6. Storage method
- **JSON** (`data/tasks.json`) is the working store: keeps types, human-readable.
- **CSV** is used for export/import and for Pandas/Excel use.
- Writes are atomic (temp file + replace) so a crash cannot corrupt the file.
- Every record is re-validated when loaded.

## 7. Expected outputs
Console table of tasks; text summary with metrics and insights; five PNG charts
(`outputs/charts/`); CSV export; test log; demo trace.

## 8. Metrics planned (Phase 3)
Completion rate, overdue open tasks, on-time %, average days to complete, hours logged,
estimate accuracy, completion by category / priority / weekday, daily trend.

## 9. Design: modules
`models.py` (data + validation + exceptions), `storage.py` (files), `manager.py` (rules),
`analysis.py` (Pandas), `charts.py` (Matplotlib), `main.py` (menu / error handling).
Each module has one job, so each can be tested alone.
