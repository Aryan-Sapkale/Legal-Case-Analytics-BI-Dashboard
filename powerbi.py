"""Generate an editable Power BI Desktop project. No external file connections."""
import base64
import json
import zlib

SCHEMA = "https://developer.microsoft.com/json-schemas/fabric/"
DEF = SCHEMA + "item/report/definition/"
MEASURES = {
    "Total cases": "COUNTROWS('Cases') + 0",
    "Completed": """CALCULATE([Total cases], KEEPFILTERS('Cases'[Status] = "Completed"))""",
    "Pending": """CALCULATE([Total cases], KEEPFILTERS('Cases'[Status] = "Pending"))""",
    "Median days": "MEDIAN('Cases'[ResolutionDays])",
    "Completion rate": "DIVIDE([Completed], [Total cases])",
    "Over 365 days": "CALCULATE([Pending], KEEPFILTERS('Cases'[AgeDays] > 365))",
    "Filings": "CALCULATE([Total cases], TREATAS(VALUES(Periods[MonthKey]), 'Cases'[FiledMonth]))",
    "Closures": "CALCULATE([Total cases], TREATAS(VALUES(Periods[MonthKey]), 'Cases'[ClosedMonth]))",
    "Outcome count": """CALCULATE(COUNTROWS('Cases'), KEEPFILTERS('Cases'[Status] = "Completed"))""",
}


def save(path, content):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(content, indent=2) + "\n", encoding="utf-8")


def table(name, rows, types):
    # Inline compressed JSON keeps the sample portable across machines.
    payload = json.dumps(rows, separators=(",", ":")).encode()
    encoded = base64.b64encode(zlib.compress(payload)[2:-4]).decode()
    chunks = [encoded[i:i+8000] for i in range(0, len(encoded), 8000)]
    m_types = {"string": "type text", "int64": "Int64.Type", "dateTime": "type date"}
    columns = [{"name": key, "dataType": typ, "sourceColumn": key, "summarizeBy": "none",
                **({"formatString": "yyyy-MM-dd"} if typ == "dateTime" else {})}
               for key, typ in types.items()]
    conversions = ", ".join('{"' + k + '", ' + m_types[v] + '}' for k, v in types.items())
    names = ", ".join(json.dumps(k) for k in types)
    query = ["let", "    Encoded = Text.Combine({",
             ",\n".join('        "' + chunk + '"' for chunk in chunks),
             "    }),",
             "    Raw = Json.Document(Binary.Decompress(Binary.FromText(Encoded, BinaryEncoding.Base64), Compression.Deflate)),",
             "    Rows = Table.FromRows(Raw, {" + names + "}),",
             '    Typed = Table.TransformColumnTypes(Rows, {' + conversions + '}, "en-US")',
             "in", "    Typed"]
    return {"name": name, "columns": columns, "partitions": [
        {"name": name, "mode": "import", "source": {"type": "m", "expression": query}}]}


def model(df):
    import pandas as pd
    rows = [[r["case_id"], r["city"], r["category"], r["status"], r["outcome"],
             r["filed"], r["closed"], r["filed"][:7], (r["closed"] or "")[:7] or None,
             r["resolution_days"], r["age_days"]] for r in json.loads(df.to_json(orient="records"))]
    types = {col: "string" for col in ["CaseID", "City", "Category", "Status", "Outcome",
                                      "Filed", "Closed", "FiledMonth", "ClosedMonth"]}
    types.update(Filed="dateTime", Closed="dateTime", ResolutionDays="int64", AgeDays="int64")
    cases = table("Cases", rows, types)
    cases["measures"] = [{"name": key, "expression": value,
                          "formatString": {"Completion rate": "0.0%", "Median days": "#,0.0"}.get(key, "#,0")}
                         for key, value in MEASURES.items()]
    months = pd.period_range(df.filed.min(), df.as_of.iloc[0], freq="M")
    periods = table("Periods", [[str(m), str(m.year)] for m in months],
                    {"MonthKey": "string", "Year": "string"})
    return {"name": "Casebook", "compatibilityLevel": 1600,
            "model": {"culture": "en-US", "sourceQueryCulture": "en-US",
                      "defaultPowerBIDataSourceVersion": "powerBI_V3",
                      "tables": [cases, periods]}}


def field(key):
    entity = "Periods" if key in ("MonthKey", "Year") else "Cases"
    kind = "Measure" if key in MEASURES else "Column"
    return {kind: {"Expression": {"SourceRef": {"Entity": entity}}, "Property": key}}


def literal(value):
    return {"expr": {"Literal": {"Value": value}}}


def visual(n, kind, rect, title, roles):
    x, y, w, h = rect
    state = {}
    for role, keys in roles.items():
        projections = []
        for key in keys:
            entity = "Periods" if key in ("MonthKey", "Year") else "Cases"
            projections.append({"field": field(key), "queryRef": entity + "." + key,
                                "nativeQueryRef": key})
        state[role] = {"projections": projections}
    query = {"queryState": state}
    if "Category" in roles and roles["Category"][0] in ("MonthKey", "Year"):
        query["sortDefinition"] = {"sort": [{"field": field(roles["Category"][0]),
                                              "direction": "Ascending"}]}
    config = {"visualType": kind, "query": query}
    if title:
        config["visualContainerObjects"] = {"title": [{"properties": {
            "show": literal("true"), "text": literal("'" + title + "'")}}]}
    if kind == "card":
        config["objects"] = {"labels": [{"properties": {"labelDisplayUnits": literal("0D"),
                                                          "fontSize": literal("30D")}}]}
    return {"$schema": DEF + "visualContainer/2.0.0/schema.json", "name": f"{n:020x}",
            "position": {"x": x, "y": y, "z": n, "width": w, "height": h, "tabOrder": n},
            "visual": config}


def export(df, root):
    report = root / "Cases.Report"
    semantic = root / "Cases.SemanticModel"
    save(root / "Cases.pbip", {
        "$schema": SCHEMA + "pbip/pbipProperties/1.0.0/schema.json", "version": "1.0",
        "artifacts": [{"report": {"path": report.name}}], "settings": {"enableAutoRecovery": True}})
    save(semantic / "definition.pbism", {"version": "1.0", "settings": {}})
    save(semantic / "model.bim", model(df))
    save(report / "definition.pbir", {
        "$schema": SCHEMA + "item/report/definitionProperties/2.0.0/schema.json",
        "version": "4.0", "datasetReference": {"byPath": {"path": "../" + semantic.name}}})
    folder = report / "definition"
    save(folder / "version.json", {"$schema": DEF + "versionMetadata/1.0.0/schema.json",
                                   "version": "2.0.0"})
    save(folder / "report.json", {"$schema": DEF + "report/2.1.0/schema.json",
                                  "themeCollection": {}})
    page_id = "e1c02a513b78a4e02c63"
    page = folder / "pages" / page_id
    save(page.parent / "pages.json", {"$schema": DEF + "pagesMetadata/1.0.0/schema.json",
                                     "pageOrder": [page_id], "activePageName": page_id})
    save(page / "page.json", {"$schema": DEF + "page/2.0.0/schema.json", "name": page_id,
                              "displayName": "Casebook | Synthetic data | 31 Dec 2025",
                              "displayOption": "FitToPage", "width": 1280, "height": 770})
    charts = [("card", (224 + i*260, 12, 252, 110), "", {"Values": [name]})
              for i, name in enumerate(["Total cases", "Completed", "Pending", "Median days"])]
    charts += [
        ("slicer", (14, 20, 194, 285), "City", {"Values": ["City"]}),
        ("slicer", (14, 320, 194, 410), "Category", {"Values": ["Category"]}),
        ("lineChart", (224, 142, 656, 280), "Monthly filings and closures",
         {"Category": ["MonthKey"], "Y": ["Filings", "Closures"]}),
        ("clusteredColumnChart", (896, 142, 364, 280), "Annual filings and closures",
         {"Category": ["Year"], "Y": ["Filings", "Closures"]}),
        ("barChart", (224, 446, 560, 300), "Case status by category",
         {"Category": ["Category"], "Y": ["Completed", "Pending"]}),
        ("clusteredBarChart", (798, 446, 462, 300), "Outcomes of completed cases",
         {"Category": ["Outcome"], "Y": ["Outcome count"]})]
    for i, spec in enumerate(charts, start=1):
        item = visual(i, *spec)
        save(page / "visuals" / item["name"] / "visual.json", item)
