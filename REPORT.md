# Productivity Tracker - Final Report

**Student:** Mohit Sehwag  |  **Course:** B.Tech AI & ML, KRMU  |  **Repository:** https://github.com/Mohitsehwag/ProductivityTracker

## 1. Objective
Build one Python application that manages tasks, stores them in files, analyses productivity
patterns with Pandas and shows them as charts, with strong input validation and testing.

## 2. Design (Phase 1)
Six modules, one job each (details in `docs/PLAN.md`): models/validation, storage, manager,
analysis, charts and the menu. Eleven task fields, six fixed categories, three priorities and a
scoring rule (weight x 10, +3 if due within 2 days, +5 if overdue) decide display order.
JSON is the working store; CSV is used for export/import.

## 3. Implementation (Phase 2)
The menu supports add, update, delete, search, display, complete and CSV export/import.
All input passes through validators before it touches data. Updates are all-or-nothing, ids are
never reused, and files are written atomically.

## 4. Analysis and visualisation (Phase 3)
Run on 46 tasks (45 sample tasks plus 1 task added during testing):

| Metric | Result |
|---|---|
| Completion rate | 73.9% (34 of 46)|
| Completed on or before due date | 70.6% |
| Average days from creation to completion | 3.4 |
| Hours logged on completed tasks | 43.1 |
| Estimate accuracy | 71.7% (tasks usually take longer than planned) |
| Open tasks that are overdue | 11 |

| Priority | Completion rate |
|---|---|
| High | 90.9% (10/11) |
| Medium | 77.8% (14/18) |
| Low | 58.8% (10/17) |

Category completion ranged from 85.7% (Personal) to 57.1% (Health). The busiest weekday was Wednesday.
Charts in `outputs/charts/`: completion trend with 7-day average, category breakdown, priority
distribution, weekday pattern and estimated-vs-actual time.

**Insights:** (1) High-priority work is finished reliably, so the priority rule matches behaviour.
(2) Health habits are the weakest category and are easily postponed. (3) Estimates are too
optimistic - adding about 30-40% buffer would improve planning. (4) 11 of the 12 open tasks are overdue, so a
weekly review of open items is needed.

*Note: the sample data is generated (`seed_data.py`, seed 42) for demonstration; replace it with real
tasks to get personal insights.*

## 5. Testing and exception handling (Phase 4)
31 automated tests pass (`outputs/test_results.txt`).

| Type | Examples |
|---|---|
| Valid | add + reload from file, case-insensitive choices, update, complete, delete, search, CSV round trip |
| Invalid | empty title, bad category/priority/status, `2026-02-30`, `10/12/2026`, negative or text minutes, unknown id, unknown field |
| Boundary | title of 80 vs 81 characters, 1 and 1440 vs 1441 minutes, leap day 2028-02-29 vs 2027-02-29, empty data set |
| Storage faults | missing file, corrupt JSON (backup kept), wrong structure, missing field, missing CSV, bad CSV rows skipped, unwritable path |

Error handling uses custom exceptions (`ValidationError`, `TaskNotFoundError`, `StorageError`).
The menu catches them and prints a friendly message, so the program never crashes on bad input;
a last-resort handler covers unexpected errors. `outputs/demo_session_trace.txt` shows real
errors being handled (empty title, bad date, bad minutes, unknown id, invalid menu choice).

## 6. Demonstration (Phase 5)
`outputs/demo_session_trace.txt` is a complete scripted run: view, add, invalid adds, update,
complete, search, delete, summary, charts, export. Screenshots are in the repository root (1_menu.png to 7_tests.png).

## 7. Limitations and future work
Single user, console interface, no recurring tasks or reminders. Possible next steps: a GUI or
web front end, recurring tasks, a SQLite store, and a weekly productivity e-mail.

## 8. Conclusion
The system covers the full flow from data entry to insight in one application, is validated by
tests, and shows measurable patterns in the data.
