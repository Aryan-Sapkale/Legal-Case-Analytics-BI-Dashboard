"""Run with python -m unittest -v from the project folder."""
import base64
import json
import sqlite3
import unittest
import zlib
import pandas as pd
from build import ROOT, FIELDS, prepare, analyze


class CaseTests(unittest.TestCase):
    def setUp(self):
        self.source = pd.read_csv(ROOT / "data/sample.csv", dtype="string")
        self.df = prepare(self.source)
        self.db = sqlite3.connect(":memory:")
        self.addCleanup(self.db.close)

    def test_snapshot(self):
        result = analyze(self.df, self.db)
        self.assertEqual(len(self.df), 1800)
        self.assertEqual(self.df.resolution_days.median(), 143)
        self.assertEqual(len(result["aged_pending"]), 72)
        self.assertEqual(result["outcomes"].completed.sum(), 1352)
        self.assertEqual(result["yearly"].pending_at_end.tolist(), [269, 361, 448])
        self.assertEqual(result["by_category"].pending.sum(), 448)
        self.assertEqual(len(result["monthly"]), 36)

    def test_each_month_against_individual_dates(self):
        m = analyze(self.df, self.db)["monthly"]
        for row in m.itertuples():
            end = pd.Period(row.period).end_time.date().isoformat()
            open_at_end = ((self.df.filed <= end) &
                           (self.df.closed.isna() | (self.df.closed > end))).sum()
            self.assertEqual(row.pending_at_end, open_at_end, end)

    def test_cross_year_quiet_month_and_same_day(self):
        rows = [["1", "A", "Civil", "2024-12-20", "2025-02-11", "Settled"],
                ["2", "B", "Family", "2025-02-28", "2025-02-28", "Dismissed"]]
        df = prepare(pd.DataFrame(rows, columns=FIELDS), "2025-02-28")
        self.assertEqual(df.resolution_days.iloc[1], 0)
        m = analyze(df, self.db)["monthly"]
        self.assertEqual(m.pending_at_end.tolist(), [1, 1, 0])
        self.assertEqual(m.closures.tolist(), [0, 0, 2])

    def test_threshold(self):
        rows = [["1", "A", "Civil", "2024-12-31", "", ""],
                ["2", "B", "Civil", "2024-12-30", "", ""]]
        df = prepare(pd.DataFrame(rows, columns=FIELDS))
        self.assertEqual(analyze(df, self.db)["aged_pending"].case_id.tolist(), ["2"])

    def test_reject_invalid_register(self):
        for change in [{"case_id": ""}, {"filed": "2026-01-01"}, {"closed": "1900-01-01"},
                       {"closed": "", "outcome": "Settled"}, {"city": "=A1"},
                       {"case_id": self.source.case_id.iloc[1]}]:
            with self.subTest(change=change), self.assertRaises(ValueError):
                raw = self.source.copy()
                for k, v in change.items():
                    raw.loc[0, k] = v
                prepare(raw)

    def test_powerbi_sample_and_visual_bindings(self):
        def read(path):
            return json.loads(path.read_text(encoding="utf-8"))

        def embedded(table):
            lines = table["partitions"][0]["source"]["expression"]
            chunks = json.loads("[" + lines[2] + "]")
            return json.loads(zlib.decompress(base64.b64decode("".join(chunks)), -15))

        root = ROOT / "PowerBI"
        report = root / read(root / "Cases.pbip")["artifacts"][0]["report"]["path"]
        semantic = report / read(report / "definition.pbir")["datasetReference"]["byPath"]["path"]
        tables = read(semantic / "model.bim")["model"]["tables"]
        cases, months = map(embedded, tables)
        self.assertEqual([r[0] for r in cases], self.df.case_id.tolist())
        self.assertEqual(sum(r[3] == "Pending" for r in cases), 448)
        self.assertEqual(sum(r[10] is not None and r[10] > 365 for r in cases), 72)
        self.assertEqual([r[0] for r in months], analyze(self.df, self.db)["monthly"].period.tolist())
        available = {(t["name"], kind, item["name"]) for t in tables
                     for kind, group in [("Column", "columns"), ("Measure", "measures")]
                     for item in t.get(group, [])}
        visuals = list(report.rglob("visual.json"))
        self.assertEqual(len(visuals), 10)
        for path in visuals:
            visual = read(path)
            self.assertEqual(visual["name"], path.parent.name)
            for role in visual["visual"]["query"]["queryState"].values():
                for projection in role["projections"]:
                    kind, field = next(iter(projection["field"].items()))
                    entity = field["Expression"]["SourceRef"]["Entity"]
                    self.assertIn((entity, kind, field["Property"]), available)


if __name__ == "__main__":
    unittest.main()
