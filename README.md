# Operations Productivity Dashboard

This is a beginner-friendly Streamlit dashboard for analysing operations productivity from two CSV files:

- `Team Handoff - Dashboard Handoff.csv`
- `Team Handoff - Monitoring Handoff.csv`

The app loads these files automatically when they are in the same folder as `app.py`. You can also upload fresh CSV files from the sidebar.

## How The Data Is Handled

The two CSV files are cleaned separately because they measure different work:

- Dashboard Handoff uses ESG2 and theme output.
- Monitoring Handoff uses URL count and monitoring theme output.

Only these common fields are combined for the overall summary:

- Date
- Analyst
- Team Type
- Hours
- Total Output
- Output per Hour

This means ESG2 is not directly mixed with URL count inside the team-specific charts.

## What The Dashboard Shows

- Overall Summary: analysts, output, hours, productivity, top performer, low performer, and delivery risk
- Dashboard Team Analysis: ESG2 output, theme output, analyst breakdown, and dashboard work mix
- Monitoring Team Analysis: URLs screened, new themes, existing themes, total themes, productivity status, and analyst breakdown
- Individual Analyst Scorecard: output, output per hour, working days, best day, lowest day, and detailed team records
- Weekly / Monthly / Quarterly / Yearly Trends: standardised productivity trend plus separate Dashboard and Monitoring trends
- Manager Insights: overload, underutilisation, improvement, coaching needs, and delivery risk

## Setup Steps

### 1. Open Terminal

Open the Terminal app on your computer.

### 2. Go To This Project Folder

Run this command:

```bash
cd /Users/avishekchakraborty/Downloads/operations-productivity-dashboard
```

### 3. Create A Python Environment

Run:

```bash
python3 -m venv .venv
```

### 4. Turn On The Environment

Run:

```bash
source .venv/bin/activate
```

### 5. Install The Required Packages

Run:

```bash
pip install -r requirements.txt
```

### 6. Start The Dashboard

Run:

```bash
streamlit run app.py
```

After that, Streamlit will show a local web address. Open that address in your browser.

## Important Data Note

The dashboard CSV has dates like `2 Jan` without a year. This first version treats those dates as 2026 because the monitoring CSV uses 2026 dates.

## How To Use It

1. Start the app with `streamlit run app.py`.
2. Use the Team Type filter to view All, Dashboard Team, or Monitoring Team.
3. Use the date range filter to focus on specific days.
4. Use the trend period filter for weekly, monthly, quarterly, yearly, daily, or custom views.
5. Use the analyst dropdown in the scorecard section to review one person.
6. Upload new CSV files in the sidebar when you want to analyse updated data.

## Files In This Project

- `app.py`: main Streamlit dashboard
- `requirements.txt`: Python packages needed to run the app
- `README.md`: simple setup and usage guide
