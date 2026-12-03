"""Productivity analysis with Pandas (Phase 3)."""
from datetime import date
from typing import Dict, List

import pandas as pd

from .models import Task

COLUMNS = ["id", "title", "category", "priority", "status", "due_date", "created_date",
           "completed_date", "estimated_minutes", "actual_minutes", "notes"]


def to_dataframe(tasks: List[Task]) -> pd.DataFrame:
    df = pd.DataFrame([t.to_dict() for t in tasks], columns=COLUMNS)
    for c in ("due_date", "created_date", "completed_date"):
        df[c] = pd.to_datetime(df[c], errors="coerce")
    for c in ("estimated_minutes", "actual_minutes"):
        df[c] = pd.to_numeric(df[c], errors="coerce")
    return df


def summary_metrics(df: pd.DataFrame, today=None) -> Dict[str, float]:
    """Headline numbers. Safe on an empty DataFrame (returns zeros)."""
    today = pd.Timestamp(today or date.today())
    total = len(df)
    done = df[df["status"] == "Completed"]
    open_ = df[df["status"] != "Completed"]
    m = {
        "total_tasks": total,
        "completed": len(done),
        "open": len(open_),
        "completion_rate_pct": round(100 * len(done) / total, 1) if total else 0.0,
        "overdue_open": int((open_["due_date"] < today).sum()) if len(open_) else 0,
        "on_time_pct": 0.0,
        "avg_days_to_complete": 0.0,
        "total_hours_logged": round(done["actual_minutes"].sum() / 60, 1) if len(done) else 0.0,
        "estimate_accuracy_pct": 0.0,
    }
    if len(done):
        m["on_time_pct"] = round(100 * (done["completed_date"] <= done["due_date"]).mean(), 1)
        m["avg_days_to_complete"] = round((done["completed_date"] - done["created_date"]).dt.days.mean(), 1)
        both = done.dropna(subset=["estimated_minutes", "actual_minutes"])
        if len(both):
            # 100% = perfect estimate; error is |actual - estimate| / estimate
            err = ((both["actual_minutes"] - both["estimated_minutes"]).abs() / both["estimated_minutes"]).mean()
            m["estimate_accuracy_pct"] = round(max(0.0, 100 * (1 - err)), 1)
    return m


def by_category(df: pd.DataFrame) -> pd.DataFrame:
    if df.empty:
        return pd.DataFrame(columns=["total", "completed", "completion_rate_pct"])
    g = df.groupby("category").agg(total=("id", "count"),
                                   completed=("status", lambda s: (s == "Completed").sum()))
    g["completion_rate_pct"] = (100 * g["completed"] / g["total"]).round(1)
    return g.sort_values("completion_rate_pct", ascending=False)


def by_priority(df: pd.DataFrame) -> pd.DataFrame:
    if df.empty:
        return pd.DataFrame(columns=["total", "completed", "completion_rate_pct"])
    g = df.groupby("priority").agg(total=("id", "count"),
                                   completed=("status", lambda s: (s == "Completed").sum()))
    g["completion_rate_pct"] = (100 * g["completed"] / g["total"]).round(1)
    return g.reindex([p for p in ["High", "Medium", "Low"] if p in g.index])


def daily_completions(df: pd.DataFrame) -> pd.Series:
    """Tasks completed per calendar day, with zero-filled gaps (needed for a honest trend line)."""
    done = df.dropna(subset=["completed_date"])
    if done.empty:
        return pd.Series(dtype=int)
    s = done.groupby("completed_date").size()
    return s.reindex(pd.date_range(s.index.min(), s.index.max()), fill_value=0)


def weekday_pattern(df: pd.DataFrame) -> pd.Series:
    done = df.dropna(subset=["completed_date"])
    order = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
    if done.empty:
        return pd.Series(0, index=order)
    return done["completed_date"].dt.day_name().value_counts().reindex(order, fill_value=0)


def generate_insights(df: pd.DataFrame, today=None) -> List[str]:
    """Plain-English findings derived from the numbers."""
    if df.empty:
        return ["No tasks yet - add some tasks to see insights."]
    m, out = summary_metrics(df, today), []
    out.append(f"Overall completion rate is {m['completion_rate_pct']}% "
               f"({m['completed']} of {m['total_tasks']} tasks).")
    cat = by_category(df)
    if len(cat) > 1:
        out.append(f"Best category: {cat.index[0]} ({cat.iloc[0]['completion_rate_pct']}% done); "
                   f"weakest: {cat.index[-1]} ({cat.iloc[-1]['completion_rate_pct']}%).")
    pri = by_priority(df)
    if "High" in pri.index and "Low" in pri.index:
        h, l = pri.loc["High", "completion_rate_pct"], pri.loc["Low", "completion_rate_pct"]
        out.append("High-priority tasks are finished more often than low-priority ones - priorities are being respected."
                   if h > l else
                   "Low-priority tasks are finished as often as high-priority ones - consider tackling High items first.")
    if m["completed"]:
        out.append(f"{m['on_time_pct']}% of completed tasks were finished on or before the due date; "
                   f"average time from creation to completion is {m['avg_days_to_complete']} days.")
        wd = weekday_pattern(df)
        if wd.sum():
            out.append(f"Most productive weekday: {wd.idxmax()} ({int(wd.max())} tasks completed).")
    if m["estimate_accuracy_pct"]:
        both = df[(df["status"] == "Completed")].dropna(subset=["estimated_minutes", "actual_minutes"])
        bias = "under-estimated" if both["actual_minutes"].sum() > both["estimated_minutes"].sum() else "over-estimated"
        out.append(f"Time estimates are {m['estimate_accuracy_pct']}% accurate; tasks are generally {bias}.")
    if m["overdue_open"]:
        out.append(f"Warning: {m['overdue_open']} open task(s) are overdue.")
    return out


def format_summary(df: pd.DataFrame, today=None) -> str:
    m = summary_metrics(df, today)
    lines = ["=== PRODUCTIVITY SUMMARY ==="]
    lines += [f"  {k.replace('_', ' '):<24}: {v}" for k, v in m.items()]
    lines += ["", "--- By category ---", by_category(df).to_string(),
              "", "--- By priority ---", by_priority(df).to_string(),
              "", "--- Insights ---"]
    lines += [f"  * {i}" for i in generate_insights(df, today)]
    return "\n".join(lines)
