"""Small, UI-independent calculations for study history."""

import csv
import io
import math
from collections import Counter
from datetime import date, timedelta

SUBJECTS = ["Math", "Science", "English", "History", "French", "Coding"]


def summarise(logs, today):
    total = sum(log["Hours"] for log in logs)
    today_hours = sum(log["Hours"] for log in logs if log["Date"] == today.isoformat())
    days = {date.fromisoformat(log["Date"]) for log in logs}
    cursor = today if today in days else today - timedelta(days=1)
    streak = 0
    while cursor in days:
        streak += 1
        cursor -= timedelta(days=1)
    xp = round(total * 100)
    return {"total_minutes": total * 60, "today_minutes": today_hours * 60, "xp": xp, "level": xp // 500 + 1, "streak": streak}


def weekly_activity(logs, today):
    totals = {}
    for log in logs:
        totals[log["Date"]] = totals.get(log["Date"], 0) + log["Hours"] * 60
    return [{"Date": (today - timedelta(days=offset)).isoformat(), "Minutes": round(totals.get((today - timedelta(days=offset)).isoformat(), 0))} for offset in range(6, -1, -1)]


def build_demo(today):
    return [{"Date": (today - timedelta(days=offset)).isoformat(), "Subject": SUBJECTS[index % len(SUBJECTS)], "Hours": minutes / 60} for index, (offset, minutes) in enumerate([(6, 45), (5, 60), (4, 30), (3, 75), (2, 45), (1, 90), (0, 30), (0, 15)])]


def to_csv(logs):
    output = io.StringIO()
    writer = csv.DictWriter(output, fieldnames=["Date", "Subject", "Hours"])
    writer.writeheader()
    writer.writerows({key: log[key] for key in ["Date", "Subject", "Hours"]} for log in logs)
    return output.getvalue()


def merge_backup(existing, restored):
    """Restore missing occurrences without duplicating a repeated import."""
    counts = Counter((log["Date"], log["Subject"], round(log["Hours"], 8)) for log in existing)
    additions = []
    for log in restored:
        key = (log["Date"], log["Subject"], round(log["Hours"], 8))
        if counts[key]:
            counts[key] -= 1
        else:
            additions.append(log)
    return additions


def read_backup(data, today):
    if len(data) > 2_000_000:
        raise ValueError("Please choose a backup smaller than 2 MB.")
    try:
        reader = csv.DictReader(io.StringIO(data.decode("utf-8-sig")))
        if reader.fieldnames != ["Date", "Subject", "Hours"]:
            raise ValueError("Use a LearnTrack backup with the columns Date, Subject, Hours.")
        result = []
        for row in reader:
            day = date.fromisoformat(row["Date"])
            hours = float(row["Hours"])
            if day > today or row["Subject"] not in SUBJECTS or not math.isfinite(hours) or not 0 < hours <= 12:
                raise ValueError("Each session needs a valid subject, a date up to today, and between 0 and 12 study hours.")
            result.append({"Date": day.isoformat(), "Subject": row["Subject"], "Hours": hours})
            if len(result) > 10_000:
                raise ValueError("Please import no more than 10,000 sessions at once.")
        return result
    except (UnicodeDecodeError, TypeError, KeyError, csv.Error, OverflowError) as error:
        raise ValueError("This file couldn't be read. Please choose a CSV downloaded from LearnTrack.") from error
    except ValueError as error:
        if str(error).startswith(("Use a LearnTrack", "Each session", "Please import")):
            raise
        raise ValueError("This backup contains an invalid date or study duration.") from error
