# Casebook | Legal Case Analytics & BI Dashboard

**Are case closures keeping up with filings?** This portfolio project follows 1,800 fictional cases filed across five cities from January 2023 through December 2025. The register starts with no outstanding cases. All results describe the simulation only.

## Open in VS Code

1. Extract the ZIP once or copy the entire **CaseAnalytics** folder. Keep the hidden `.vscode` folder and `assets` with `index.html`.
2. In VS Code, choose **File > Open Folder** and select **CaseAnalytics**. Alternatively, open [Casebook.code-workspace](Casebook.code-workspace).
3. Press **F5**. The first launch option opens Chrome. To choose Edge, use **Run and Debug** and select **Casebook - Open dashboard in Edge**. See the [VS Code browser debugging guide](https://code.visualstudio.com/docs/nodejs/browser-debugging).
4. Click **Pending**. The case register should show 448 matches. Click **Overview** to return.

No Python setup, server, API key or browser extension is needed to run the included dashboard. You can also double-click [index.html](index.html) in File Explorer. The image below is a screenshot. Static previews cannot run the controls.

![Dashboard with monthly trends, category totals, outcomes and pending case ages](preview.png)

### Edit the project

| File | What to change |
|---|---|
| [index.html](index.html) | Dashboard layout and controls |
| [assets/style.css](assets/style.css) | Colours, typography and responsive layout |
| [assets/app.js](assets/app.js) | Charts, filters, register and CSV export |
| [data/sample.csv](data/sample.csv) | Fictional source cases |
| [build.py](build.py) and [analysis.sql](analysis.sql) | Data checks, calculations and SQLite views |
| [powerbi.py](powerbi.py) | Report visuals, DAX measures and embedded Power Query data |

Save front-end changes and refresh the browser. The sample data in `assets/data.js` is generated. Rebuild after changing the data or analysis, or to update the standalone copy in `report/Dashboard.html`.

## Start with a two-minute demo

1. Open [Dashboard.html](report/Dashboard.html) in a browser. Everything runs locally. The summary shows 1,352 completed cases and 448 pending on 31 December 2025.
2. Select **Yearly**. In 2025 the register added 682 filings and recorded 595 closures. The backlog rose by 87 cases, from 361 to 448. Some 2025 closures were filed in earlier years.
3. Select **Civil**. Of 467 cases, 157 were still pending. Choose **View over 365 days** to see the 35 oldest pending civil cases and export the selection.
4. Select **Reset**, then **Overview**. Compare Civil with Property. Civil has more pending cases, while Property has a higher pending share (97 of 260, or 37.3%, versus 157 of 467, or 33.6%).
5. Open [Casebook.xlsx](Casebook.xlsx) to check the annual totals and category formulas. The Cases tab contains the filterable register. This workbook is a fixed copy of the sample. The source rows are independent of the browser filters.

## Optional Python rebuild

Use Python 3.11 or 3.12. In PowerShell, open the extracted folder containing this README. The following commands create a project environment, install Pandas, rebuild the reports and run the tests.

```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe build.py
.\.venv\Scripts\python.exe -m unittest -v
```

If your Python installation provides the `python` command instead of `py`, use `python -m venv .venv` for the first step. After setup, **Ctrl+Shift+B** in VS Code rebuilds the reports. Use **Terminal > Run Task** to run the test task. Create the environment again after moving to a different computer.

The sample is already included. Running `python sample.py` separately recreates it with a fixed random seed and overwrites `data/sample.csv`. The generator assigns durations using different distributions by category, so differences between categories are partly built into the simulation.

**Save a copy of any edits to PowerBI before rebuilding.** The default build writes the browser dashboard, CSVs, SQLite database and Power BI project. It leaves the Excel snapshot and screenshot unchanged.

### Follow one case from the CSV to a chart

- **Python and Pandas**. In [build.py](build.py), read `prepare()`. It trims whitespace, rejects duplicate IDs, checks dates and requires an outcome for every closure. A blank closure means the case is pending.
- **SQL**. Open [analysis.sql](analysis.sql). The `events` view gives each filing and each closure its own row. The `monthly` view adds months with no activity and accumulates filings minus closures. The `yearly` view calculates year-end balances. Both use the same event dates.
- **Dashboard**. [index.html](index.html) loads the validated rows. City and category filters update the overview and register. Click a metric, category, outcome or age group to see its cases. Status, outcome and ID search apply only to the register. Hover over a line chart or use Tab to inspect individual periods.
- **Excel**. In Summary, compare the pending total in E14 with the final balance in F21. The first counts case statuses. The second rolls each year's opening balance forward by filings less closures. Both should show 448.
- **Power BI**. [powerbi.py](powerbi.py) defines the measures, embeds the sample and writes the visual definitions. The separate Periods table lets each trend measure select the appropriate date without changing the other measure.

### Try the SQL

Open `report/cases.sqlite` in a SQLite client. This query finds where to start reviewing older pending cases.

```sql
SELECT category, COUNT(*) AS pending_over_one_year
FROM aged_pending
GROUP BY category
ORDER BY pending_over_one_year DESC;
```

Civil and Property account for 57 of the 72 cases over 365 days old (79.2%). To look for an explanation, you would need more fields such as hearing dates and reasons for delay.

**Practice exercise**. Replace `category` with `city` in both places. Filter the dashboard by the top city, then open the cases over 365 days. Confirm that the register count matches SQL.

## Open the editable Power BI report

1. Extract the entire folder. Keep `Cases.Report` and `Cases.SemanticModel` together beside [Cases.pbip](PowerBI/Cases.pbip).
2. Open that project with Power BI Desktop. If the project option is unavailable, check Desktop's preview features for project and enhanced report format support. Restart after changing settings.
3. Choose **Home > Refresh** to load the embedded sample. You can inspect the local Power Query expressions in the model. No database login or web connection is part of those queries.
4. Confirm 1,800 total, 1,352 completed, 448 pending and 143 median days. Select Pune and Civil to check 154 total, 106 completed and 48 pending. Save a copy as a PBIX for sharing after reviewing the visuals.

The project files and visual references have been checked programmatically. Power BI Desktop rendering and DAX execution still need a local check. Microsoft documents the [project structure](https://learn.microsoft.com/en-us/power-bi/developer/projects/projects-overview), [report folder](https://learn.microsoft.com/en-us/power-bi/developer/projects/projects-report) and [model folder](https://learn.microsoft.com/en-us/power-bi/developer/projects/projects-dataset).

### Recreate the report manually for practice

Import `report/cases.csv` as a table called **Cases**, using the original lowercase column names. Set the two dates to Date and the day counts to Whole number. Create each measure separately with **New measure**.

```dax
Total cases = COUNTROWS('Cases') + 0
Completed = CALCULATE([Total cases], KEEPFILTERS('Cases'[status] = "Completed"))
Pending = CALCULATE([Total cases], KEEPFILTERS('Cases'[status] = "Pending"))
Completion rate = DIVIDE([Completed], [Total cases])
Median days = MEDIAN('Cases'[resolution_days])
```

Use four cards for total, completed, pending and median days. Use city and category slicers, a stacked bar with category and the two status measures, and an outcome bar with Completed. Exclude blank outcomes on that bar.

For a quick unfiltered trend, import `report/monthly.csv` and `report/yearly.csv` as separate tables and plot filings and closures against period and year. These precomputed totals stay fixed when the Cases slicers change. To make both charts respond to filters, use the supplied project's approach instead. Import just the unique period column from monthly.csv as **Periods**, rename it **MonthKey** and keep it as text. Add a Year column using `Year = LEFT(Periods[MonthKey], 4)`. Leave the tables disconnected. Create the following two calculated columns on Cases.

```dax
FiledMonth = FORMAT('Cases'[filed], "yyyy-MM")
ClosedMonth = IF(ISBLANK('Cases'[closed]), BLANK(), FORMAT('Cases'[closed], "yyyy-MM"))
```

Then add these two measures. Use MonthKey and Year from Periods for the two chart axes and sort ascending.

```dax
Filings = CALCULATE([Total cases], TREATAS(VALUES(Periods[MonthKey]), 'Cases'[FiledMonth]))
Closures = CALCULATE([Total cases], TREATAS(VALUES(Periods[MonthKey]), 'Cases'[ClosedMonth]))
```

## Metric definitions and limits

| Measure | Calculation |
|---|---|
| Pending at period end | Prior balance + filings in period − closures in period |
| Completion rate | Completed by the snapshot divided by all selected filings |
| Resolution days | Closure date minus filing date, for completed cases only |
| Pending age | Snapshot date minus filing date, for pending cases only |
| Outcome share | Cases with that outcome divided by completed cases |
| Aged pending | Open strictly more than 365 calendar days |

A recent filing has had less time to close. The median excludes pending cases, so it cannot predict how long a newly filed case will take. The model assumes one filing and at most one closure per case. Reopened cases require a separate event history.

## Use another anonymized dataset

Use a CSV with one row per case and exactly these six fields. Dates use YYYY-MM-DD. Keep both final fields empty for open cases.

```csv
case_id,city,category,filed,closed,outcome
EX-001,Pune,Civil,2024-05-02,2025-01-07,Settled
EX-002,Pune,Family,2025-05-08,,
```

Keep the file outside the repository and provide the correct snapshot date. For example, with the environment above and the CSV in the parent folder, run

```powershell
.\.venv\Scripts\python.exe build.py --input ..\my.local.csv --as-of 2025-12-31
```

This writes a separate `local_report` containing the dashboard, SQLite database and CSVs. It leaves the demo, Excel and Power BI files alone. The HTML embeds every record. Use only data you may process and share, and keep private reports out of version control.
