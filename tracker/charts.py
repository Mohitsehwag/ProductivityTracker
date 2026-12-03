"""Chart generation with Matplotlib (Phase 3). Saves PNG files - no display needed."""
import os
from typing import List

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

from .analysis import by_category, by_priority, daily_completions, weekday_pattern
from .models import StorageError

COLORS = {"done": "#2a9d8f", "open": "#e9c46a", "High": "#e76f51", "Medium": "#f4a261", "Low": "#8ab17d"}


def _save(fig, out_dir: str, name: str) -> str:
    try:
        os.makedirs(out_dir, exist_ok=True)
        path = os.path.join(out_dir, name)
        fig.tight_layout()
        fig.savefig(path, dpi=130)
        return path
    except OSError as e:
        raise StorageError(f"Cannot save chart {name}: {e}")
    finally:
        plt.close(fig)


def completion_trend(df: pd.DataFrame, out_dir: str) -> str:
    fig, ax = plt.subplots(figsize=(8, 4.2))
    s = daily_completions(df)
    if s.empty:
        ax.text(0.5, 0.5, "No completed tasks yet", ha="center", va="center")
    else:
        ax.bar(s.index, s.values, color=COLORS["done"], label="Completed per day")
        ax.plot(s.index, s.rolling(7, min_periods=1).mean(), color="#264653", lw=2, label="7-day average")
        ax.legend()
        fig.autofmt_xdate()
    ax.set_title("Task Completion Trend"); ax.set_xlabel("Date"); ax.set_ylabel("Tasks completed")
    return _save(fig, out_dir, "completion_trend.png")


def category_chart(df: pd.DataFrame, out_dir: str) -> str:
    fig, ax = plt.subplots(figsize=(8, 4.2))
    g = by_category(df)
    if g.empty:
        ax.text(0.5, 0.5, "No data", ha="center", va="center")
    else:
        g = g.sort_index()
        x = range(len(g))
        ax.bar(x, g["completed"], color=COLORS["done"], label="Completed")
        ax.bar(x, g["total"] - g["completed"], bottom=g["completed"], color=COLORS["open"], label="Still open")
        ax.set_xticks(list(x)); ax.set_xticklabels(g.index)
        for i, (c, t) in enumerate(zip(g["completed"], g["total"])):
            ax.text(i, t + 0.1, f"{int(c)}/{int(t)}", ha="center", fontsize=9)
        ax.legend()
    ax.set_title("Tasks by Category (completed vs open)"); ax.set_xlabel("Category"); ax.set_ylabel("Number of tasks")
    return _save(fig, out_dir, "category_breakdown.png")


def priority_chart(df: pd.DataFrame, out_dir: str) -> str:
    fig, ax = plt.subplots(figsize=(5.5, 4.5))
    g = by_priority(df)
    if g.empty or g["total"].sum() == 0:
        ax.text(0.5, 0.5, "No data", ha="center", va="center")
    else:
        ax.pie(g["total"], labels=[f"{p} ({int(n)})" for p, n in zip(g.index, g["total"])],
               colors=[COLORS[p] for p in g.index], autopct="%1.0f%%", startangle=90)
    ax.set_title("Task Distribution by Priority")
    return _save(fig, out_dir, "priority_distribution.png")


def weekday_chart(df: pd.DataFrame, out_dir: str) -> str:
    fig, ax = plt.subplots(figsize=(8, 4.2))
    wd = weekday_pattern(df)
    ax.bar([d[:3] for d in wd.index], wd.values, color="#457b9d")
    ax.set_title("Completed Tasks by Weekday"); ax.set_xlabel("Weekday"); ax.set_ylabel("Tasks completed")
    return _save(fig, out_dir, "weekday_pattern.png")


def estimate_chart(df: pd.DataFrame, out_dir: str) -> str:
    fig, ax = plt.subplots(figsize=(5.5, 5))
    d = df[df["status"] == "Completed"].dropna(subset=["estimated_minutes", "actual_minutes"])
    if d.empty:
        ax.text(0.5, 0.5, "No data", ha="center", va="center")
    else:
        ax.scatter(d["estimated_minutes"], d["actual_minutes"], color="#6a4c93", alpha=0.75)
        hi = max(d["estimated_minutes"].max(), d["actual_minutes"].max()) * 1.05
        ax.plot([0, hi], [0, hi], "--", color="grey", label="Perfect estimate")
        ax.legend()
    ax.set_title("Estimated vs Actual Time"); ax.set_xlabel("Estimated (min)"); ax.set_ylabel("Actual (min)")
    return _save(fig, out_dir, "estimate_vs_actual.png")


def generate_all(df: pd.DataFrame, out_dir: str = "outputs/charts") -> List[str]:
    return [completion_trend(df, out_dir), category_chart(df, out_dir), priority_chart(df, out_dir),
            weekday_chart(df, out_dir), estimate_chart(df, out_dir)]
