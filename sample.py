"""Create a fictional register for the 2023–25 demonstration."""
from pathlib import Path
import random
from datetime import date, timedelta
import pandas as pd


def generate():
    rng = random.Random(76)
    rows = []
    cutoff = date(2025, 12, 31)
    durations = {"Civil": 290, "Commercial": 190, "Family": 215,
                 "Consumer": 115, "Labour": 165, "Property": 380}
    for year, volume in [(2023, 520), (2024, 598), (2025, 682)]:
        for _ in range(volume):
            start = date(year, 1, 1)
            days = (date(year + 1, 1, 1) - start).days
            filed = start + timedelta(days=rng.randrange(days))
            city = rng.choices(["Pune", "Mumbai", "Nagpur", "Nashik", "Jalgaon"],
                               [32, 28, 17, 14, 9])[0]
            category = rng.choices(list(durations), [26, 18, 16, 15, 11, 14])[0]
            length = round(rng.gammavariate(1.65, durations[category] / 1.65))
            end = filed + timedelta(days=max(1, length))
            outcome = rng.choices(["Judgment", "Settled", "Withdrawn", "Dismissed"],
                                  [43, 31, 12, 14])[0]
            rows.append([f"LC-{len(rows)+1:04}", city, category, filed,
                         end if end <= cutoff else None, outcome if end <= cutoff else None])
    return pd.DataFrame(rows, columns=["case_id", "city", "category", "filed", "closed", "outcome"])


if __name__ == "__main__":
    path = Path(__file__).parent / "data" / "sample.csv"
    path.parent.mkdir(exist_ok=True)
    generate().to_csv(path, index=False)
    print(f"Wrote {path}")
