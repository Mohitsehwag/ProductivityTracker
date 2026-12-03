# Productivity Tracker

A single Python application for task management and productivity analysis:
add / update / delete / search / display tasks, save to JSON or CSV, analyse with Pandas
and visualise with Matplotlib. Built as a 5-phase course project.

## Requirements
Python 3.9+ and `pip install -r requirements.txt` (pandas, matplotlib).

## How to run
```bash
pip install -r requirements.txt
python seed_data.py        # optional: load 45 reproducible sample records
python main.py             # start the menu application
python -m unittest -v      # run the 31 tests
```
Optional: `TRACKER_DATA=other.json python main.py` uses a different data file.

## Menu
| Option | Action |
|---|---|
| 1 | Add task (validated) |
| 2 | View all tasks, open + most urgent first (`!` = overdue) |
| 3 | Update task (Enter keeps current value) |
| 4 | Mark complete (optional actual minutes) |
| 5 | Delete task (asks for confirmation) |
| 6 | Search by keyword and/or category / priority / status |
| 7 | Productivity summary with metrics and insights |
| 8 | Generate 5 charts into `outputs/charts/` |
| 9 | Export to CSV / import from CSV |

## Project structure
```
ProductivityTracker/
  main.py              menu application (entry point)
  seed_data.py         creates sample data
  tracker/             models.py  storage.py  manager.py  analysis.py  charts.py
  tests/               test_tracker.py  (31 tests)
  data/                tasks.json  sample_tasks.csv  tasks_export.csv
  outputs/             charts/  demo_session_trace.txt  test_results.txt
  docs/                PLAN.md (Phase 1)  demo_input.txt
  screenshots/         your own terminal screenshots
  REPORT.md            final report (Phase 5)
```

## Phase -> evidence map
| Phase | Evidence |
|---|---|
| 1 Design and planning | `docs/PLAN.md` |
| 2 Implementation and storage | `tracker/models.py, storage.py, manager.py`, `main.py`, `data/` |
| 3 Analysis and charts | `tracker/analysis.py, charts.py`, `outputs/charts/` |
| 4 Testing and exceptions | `tests/test_tracker.py`, `outputs/test_results.txt` |
| 5 Report and demo | `REPORT.md`, `outputs/demo_session_trace.txt`, `screenshots/` |

## Regenerate the evidence
```bash
python seed_data.py
cp data/tasks.json /tmp/demo.json
TRACKER_DATA=/tmp/demo.json python main.py < docs/demo_input.txt > outputs/demo_session_trace.txt
python -m unittest -v > outputs/test_results.txt 2>&1
```

## Screenshots
Run `python main.py`, then capture the menu, adding a task, an error message, the summary
(option 7) and the chart-generation step (option 8). Save them in `screenshots/`.
