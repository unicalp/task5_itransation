# Mining Ops Simulator & Dashboard

Task 5 of the Itransition data engineering internship: daily output data for the Weyland-Yutani mines.

- Spreadsheet (data generator): https://docs.google.com/spreadsheets/d/1DWzbaK0HkVPLziJG_6I1-k8x9KAephkXPl3wmPMTgFE/edit?usp=sharing
- Dashboard: https://task5itransation-rp37l54iufldzftrt7ph7i.streamlit.app

## How it works

1. The Google Sheet makes the daily output of every mine with formulas only (no script).
   The `panel` tab has the settings. The `data` tab has the result as a tall table: `date`, `mine`, `output`.
2. The dashboard reads the `data` tab as CSV.
   The sheet makes new random numbers after every edit. The dashboard keeps its copy until you press **Refresh data**.
3. The dashboard shows statistics, anomalies and charts, and builds a PDF report.

## Generator (Google Sheet)

Each tab is one step.

| Tab | What it does |
|---|---|
| `panel` | settings: dates, mines, distribution, correlation, weekday factors, growth, events |
| `noise` | random numbers (standard normal) |
| `smooth` | makes each day depend on the day before (correlation setting) |
| `base` | turns the numbers into the chosen distribution (normal or uniform) |
| `hits` | which mines each event hits (probability setting) |
| `bell` | how strong each event is on each day (bell shape) |
| `wide` | base x weekday factor x growth x events, one column per mine |
| `data` | the same numbers as a tall table for the dashboard |

## Dashboard

- **Statistics**: mean, standard deviation, median and IQR for every mine and for the total.
- **Anomalies**: four tests. Their settings are in the left panel.
  - IQR rule: the day is outside `Q1 - k*IQR ... Q3 + k*IQR`.
  - Z-score: the day is more than `limit` standard deviations away from the mean.
  - Moving average: the day is more than `limit` percent away from the average of the last N days.
  - Grubbs' test: a statistical test for one outlier, repeated until no outlier is left.
- **Chart**: line, bar or stacked chart with a polynomial trend line (degree 1 to 4). Anomalies are marked with red diamonds.
- **Report**: the button builds a PDF with the statistics, the test settings, the charts and one section for every anomaly.

## Files

| File | What is inside |
|---|---|
| `main.py` | the Streamlit page |
| `analysis.py` | statistics, anomaly tests, trend line |
| `charts.py` | Altair charts |
| `report.py` | PDF report (ReportLab) |
| `requirements.txt` | packages |
| `.streamlit/config.toml` | light theme |

## Run it on your computer

```
pip install -r requirements.txt
streamlit run main.py
```

## Known limits

- The IQR rule, the z-score and Grubbs' test compare each day with the whole period. With a strong growth trend they mostly find the high days at the end. The moving average test does not have this problem.
- The moving average test also flags normal weekend drops when the weekend factors are very low (for example 0.4).
- In the PDF tables, mine names with non-Latin letters are not printed correctly.
- The charts have 8 colors. With more than 8 mines, the last ones are shown together as "Other" in the stacked chart.
