"""Sleep cycle wake planner.

Works in ~90-minute sleep cycles: given a wake time it suggests
bedtimes, given a bedtime it suggests wake times, and it tracks a
week of sleep to estimate sleep debt and consistency.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta

CYCLE_MINUTES = 90
DEFAULT_LATENCY = 14  # average minutes to fall asleep

def parse_time(text: str) -> datetime:
    return datetime.strptime(text.strip(), "%H:%M").replace(
        year=2026, month=1, day=1)

def fmt(moment: datetime) -> str:
    return moment.strftime("%I:%M %p").lstrip("0")

def bedtimes_for_wake(wake: str, latency: int = DEFAULT_LATENCY,
                      cycles: range = range(6, 2, -1)) -> list[dict]:
    """Bedtimes so waking lands at the end of a full cycle."""
    wake_dt = parse_time(wake)
    options = []
    for n in cycles:
        sleep = timedelta(minutes=n * CYCLE_MINUTES + latency)
        bed = wake_dt - sleep
        options.append({
            "cycles": n,
            "sleep_hours": round(n * CYCLE_MINUTES / 60, 1),
            "bedtime": fmt(bed),
            "quality": "ideal" if n >= 5 else "okay" if n == 4 else "short",
        })
    return options

def wake_times_for_bed(bed: str, latency: int = DEFAULT_LATENCY,
                       cycles: range = range(3, 7)) -> list[dict]:
    bed_dt = parse_time(bed)
    options = []
    for n in cycles:
        wake = bed_dt + timedelta(minutes=n * CYCLE_MINUTES + latency)
        options.append({
            "cycles": n,
            "sleep_hours": round(n * CYCLE_MINUTES / 60, 1),
            "wake": fmt(wake),
            "quality": "ideal" if n >= 5 else "okay" if n == 4 else "short",
        })
    return options

def sleep_duration(bed: str, wake: str) -> float:
    """Hours between bedtime and wake time (handles past midnight)."""
    bed_dt, wake_dt = parse_time(bed), parse_time(wake)
    if wake_dt <= bed_dt:
        wake_dt += timedelta(days=1)
    return (wake_dt - bed_dt).total_seconds() / 3600

def grogginess_risk(bed: str, wake: str,
                    latency: int = DEFAULT_LATENCY) -> str:
    """Waking mid-cycle (deep sleep) tends to feel groggy."""
    minutes = sleep_duration(bed, wake) * 60 - latency
    position = minutes % CYCLE_MINUTES
    if position <= 15 or position >= 75:
        return "low - waking near a cycle boundary"
    if 30 <= position <= 60:
        return "high - likely waking from deep sleep"
    return "medium - mid light-sleep stage"

@dataclass
class Night:
    day: str
    bed: str
    wake: str

    @property
    def hours(self) -> float:
        return sleep_duration(self.bed, self.wake)

def weekly_report(nights: list[Night], target_hours: float = 8.0) -> dict:
    total = sum(n.hours for n in nights)
    debt = sum(max(0.0, target_hours - n.hours) for n in nights)
    wake_minutes = []
    for n in nights:
        t = parse_time(n.wake)
        wake_minutes.append(t.hour * 60 + t.minute)
    spread = max(wake_minutes) - min(wake_minutes) if wake_minutes else 0
    return {
        "nights": len(nights),
        "average_hours": round(total / len(nights), 2) if nights else 0,
        "sleep_debt_hours": round(debt, 2),
        "wake_time_spread_min": spread,
        "consistency": ("steady" if spread <= 30 else
                        "variable" if spread <= 90 else "erratic"),
        "short_nights": [n.day for n in nights if n.hours < 6.5],
    }

def recovery_plan(debt_hours: float, nights: int = 4) -> list[str]:
    if debt_hours <= 0:
        return ["No debt to repay. Keep the same schedule."]
    extra = min(90, round(debt_hours * 60 / nights))
    return [
        f"Go to bed about {extra} minutes earlier for {nights} nights.",
        "Keep the wake time fixed; shift only the bedtime.",
        "Avoid naps longer than 20 minutes after 3 PM.",
        "Get bright light within 30 minutes of waking.",
    ]

def wind_down_routine(bed: str) -> list[tuple[str, str]]:
    bed_dt = parse_time(bed)
    steps = [(60, "Dim lights, screens to night mode"),
             (45, "Warm shower or light stretching"),
             (30, "Read or journal; plan tomorrow"),
             (10, "Brush teeth, cool dark room"),
             (0, "Lights out")]
    return [(fmt(bed_dt - timedelta(minutes=m)), label)
            for m, label in steps]

if __name__ == "__main__":
    print("=== Sleep Cycle Wake Planner ===")
    print("Wake at 6:30 AM -> go to bed at:")
    for opt in bedtimes_for_wake("06:30"):
        print(f"  {opt['bedtime']:>8}  {opt['cycles']} cycles "
              f"({opt['sleep_hours']} h, {opt['quality']})")
    print("\nIn bed at 10:45 PM -> wake at:")
    for opt in wake_times_for_bed("22:45"):
        print(f"  {opt['wake']:>8}  {opt['cycles']} cycles "
              f"({opt['sleep_hours']} h, {opt['quality']})")
    print("\nGrogginess 11:00 PM -> 6:30 AM:",
          grogginess_risk("23:00", "06:30"))
    week = [Night("Mon", "23:00", "06:30"), Night("Tue", "23:20", "06:30"),
            Night("Wed", "00:10", "06:45"), Night("Thu", "23:05", "06:30"),
            Night("Fri", "23:40", "07:00"), Night("Sat", "00:30", "08:30"),
            Night("Sun", "23:00", "06:30")]
    report = weekly_report(week)
    print("\nWeekly report:", report)
    print("Recovery plan:")
    for step in recovery_plan(report["sleep_debt_hours"]):
        print(" -", step)
    print("\nWind-down for 10:45 PM bedtime:")
    for time, label in wind_down_routine("22:45"):
        print(f"  {time:>8}  {label}")
