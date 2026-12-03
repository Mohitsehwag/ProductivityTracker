"""Creates reproducible sample records (data/tasks.json + data/sample_tasks.csv).

Run:  python seed_data.py
"""
import random
from datetime import date, timedelta

from tracker.models import Task
from tracker.storage import JsonStorage

TITLES = {
    "Study": ["Revise Python loops", "Read OS chapter 3", "Solve maths worksheet", "Prepare for quiz",
              "Watch ML lecture", "Make notes on Linux commands", "Practice SQL queries"],
    "Coding": ["Write shell script", "Fix bug in API client", "Build portfolio page", "Push code to GitHub",
               "Practice pandas exercises", "Refactor utility functions", "Write unit tests"],
    "Project": ["Draft project report", "Design database schema", "Capstone README", "Prepare demo slides",
                "Collect project screenshots", "Team meeting notes"],
    "Personal": ["Pay hostel fees", "Call family", "Clean desk", "Plan weekend trip", "Buy stationery"],
    "Health": ["Morning walk", "Gym session", "Sleep before 11pm", "Yoga practice", "Drink 3L water"],
    "Other": ["Renew library card", "Update LinkedIn profile", "Organise files"],
}


def build_sample(n=45, seed=42):
    rng = random.Random(seed)
    start = date(2026, 11, 1)
    pool = [(c, t) for c, ts in TITLES.items() for t in ts]
    rng.shuffle(pool)
    tasks = []
    for i in range(1, n + 1):
        cat, title = pool[(i - 1) % len(pool)]
        created = start + timedelta(days=rng.randint(0, 24))
        due = created + timedelta(days=rng.randint(1, 9))
        prio = rng.choices(["Low", "Medium", "High"], weights=[3, 4, 3])[0]
        est = rng.choice([20, 30, 45, 60, 90, 120, 180])
        # higher priority -> more likely to be finished
        done_prob = {"Low": 0.6, "Medium": 0.75, "High": 0.9}[prio]
        status, completed, actual = "Pending", None, None
        if rng.random() < done_prob:
            status = "Completed"
            completed = min(created + timedelta(days=rng.randint(0, 8)), date(2026, 12, 2))
            completed = max(completed, created)
            actual = max(5, int(est * rng.uniform(0.7, 1.7)))
        elif rng.random() < 0.3:
            status = "In Progress"
        tasks.append(Task(
            id=i, title=title, category=cat, priority=prio, status=status,
            due_date=due.isoformat(), created_date=created.isoformat(),
            completed_date=completed.isoformat() if completed else None,
            estimated_minutes=est, actual_minutes=actual,
            notes="sample record"))
    return tasks


if __name__ == "__main__":
    tasks = build_sample()
    JsonStorage("data/tasks.json").save(tasks)
    JsonStorage.export_csv(tasks, "data/sample_tasks.csv")
    print(f"Created {len(tasks)} sample tasks -> data/tasks.json and data/sample_tasks.csv")
