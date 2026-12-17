"""Validate the register, derive case metrics and build portable reporting files."""
import argparse
import json
from pathlib import Path
import sqlite3
import pandas as pd

ROOT = Path(__file__).resolve().parent
CUTOFF = "2025-12-31"
FIELDS = ["case_id", "city", "category", "filed", "closed", "outcome"]


def prepare(raw, as_of=CUTOFF):
    df = raw[FIELDS].copy()
    for col in FIELDS:
        df[col] = df[col].astype("string").str.strip().replace("", pd.NA)
    if df.empty or df[FIELDS[:4]].isna().any().any():
        raise ValueError("Each case needs an ID, city, category and filing date.")
    if df.case_id.str.casefold().duplicated().any():
        raise ValueError("Duplicate case ID")
    for col in ["case_id", "city", "category", "outcome"]:
        if df[col].str.contains(r"^[=+@-]|[\x00-\x1f]", na=False).any():
            raise ValueError(f"Unsupported spreadsheet prefix or control character in {col}")
    for col in ["filed", "closed"]:
        df[col] = pd.to_datetime(df[col], format="%Y-%m-%d", errors="raise")
    cutoff = pd.to_datetime(as_of, format="%Y-%m-%d", errors="raise")
    if pd.isna(cutoff) or df.filed.isna().any() or (df.filed > cutoff).any() or (
            (df.closed < df.filed) | (df.closed > cutoff)).any():
        raise ValueError("Expected filing <= closure <= snapshot date.")
    if (df.closed.isna() != df.outcome.isna()).any():
        raise ValueError("Closure date and outcome must be supplied together.")
    df["status"] = df.closed.isna().map({True: "Pending", False: "Completed"})
    df["resolution_days"] = (df.closed - df.filed).dt.days.astype("Int64")
    df["age_days"] = (cutoff - df.filed).dt.days.where(df.closed.isna()).astype("Int64")
    df["as_of"] = cutoff.strftime("%Y-%m-%d")
    for col in ["filed", "closed"]:
        df[col] = df[col].dt.strftime("%Y-%m-%d")
    return df.sort_values(["filed", "case_id"]).reset_index(drop=True)


def analyze(df, db):
    df.to_sql("cases", db, index=False, if_exists="replace")
    db.execute("CREATE UNIQUE INDEX case_key ON cases(case_id)")
    db.executescript((ROOT / "analysis.sql").read_text(encoding="utf-8"))
    results = {name: pd.read_sql_query(f"SELECT * FROM {name}", db)
               for name in ["by_category", "outcomes", "monthly", "yearly", "aged_pending"]}
    m = results["monthly"]
    if (m.filings.sum() != len(df) or m.closures.sum() != df.closed.notna().sum()
            or m.pending_at_end.iloc[-1] != df.closed.isna().sum()
            or (m.pending_at_end < 0).any()):
        raise RuntimeError("Case totals do not reconcile.")
    return results


def build(source, as_of, out, demo):
    df = prepare(pd.read_csv(source, dtype="string", keep_default_na=False), as_of)
    out.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(":memory:") as db:
        results = analyze(df, db)
        target = sqlite3.connect(out / "cases.sqlite")
        try:
            db.backup(target)
        finally:
            target.close()
    for name, frame in {"cases": df, **results}.items():
        frame.to_csv(out / f"{name}.csv", index=False)
    data = {"rows": json.loads(df.to_json(orient="records")), "demo": demo}
    payload = json.dumps(data, ensure_ascii=True, separators=(",", ":")).replace("<", r"\u003c")
    # index.html is the editable app. Also bundle a single-file copy for sharing.
    assets = ROOT / "assets"
    data_js = "window.CASEBOOK = " + payload + ";\n"
    html = (ROOT / "index.html").read_text(encoding="utf-8")
    css = (assets / "style.css").read_text(encoding="utf-8")
    app = (assets / "app.js").read_text(encoding="utf-8")
    html = html.replace('<link rel="stylesheet" href="assets/style.css">', f"<style>{css}</style>")
    html = html.replace('<script src="assets/app.js"></script>', f"<script>{app}</script>")
    html = html.replace('<script src="assets/data.js"></script>', f"<script>{data_js}</script>")
    (out / "Dashboard.html").write_text(html, encoding="utf-8")
    if demo:
        (assets / "data.js").write_text(data_js, encoding="utf-8")
        from powerbi import export
        export(df, ROOT / "PowerBI")
    print(results["yearly"].to_string(index=False))
    print(results["by_category"].to_string(index=False))
    print(f"Dashboard saved to {out}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", type=Path, help="Local anonymized CSV")
    parser.add_argument("--as-of", default=CUTOFF, help="Snapshot in YYYY-MM-DD format")
    args = parser.parse_args()
    demo = args.input is None and args.as_of == CUTOFF
    build(args.input or ROOT / "data/sample.csv", args.as_of,
          ROOT / ("report" if demo else "local_report"), demo)
