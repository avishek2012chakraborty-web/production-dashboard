from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st


DASHBOARD_FILE = Path("Team Handoff - Dashboard Handoff.csv")
MONITORING_FILE = Path("Team Handoff - Monitoring Handoff.csv")
DEFAULT_YEAR = 2026


st.set_page_config(
    page_title="Operations Productivity Dashboard",
    page_icon=":bar_chart:",
    layout="wide",
)


st.markdown(
    """
    <style>
    .block-container {
        padding-top: 1.4rem;
        padding-bottom: 2rem;
    }
    [data-testid="stMetric"] {
        background: #ffffff;
        border: 1px solid #e7e9ef;
        border-radius: 8px;
        padding: 14px 16px;
        box-shadow: 0 1px 2px rgba(18, 25, 38, 0.04);
    }
    h1, h2, h3 {
        letter-spacing: 0;
    }
    .small-note {
        color: #667085;
        font-size: 0.92rem;
        margin-top: -0.5rem;
    }
    </style>
    """,
    unsafe_allow_html=True,
)


def safe_number(series: pd.Series) -> pd.Series:
    """Convert messy spreadsheet values into usable numbers."""
    cleaned = (
        series.astype(str)
        .str.replace(",", "", regex=False)
        .str.replace("%", "", regex=False)
        .str.strip()
        .replace({"": "0", "nan": "0", "None": "0"})
    )
    return pd.to_numeric(cleaned, errors="coerce").fillna(0)


def clean_name(series: pd.Series) -> pd.Series:
    """Make analyst names consistent enough for grouping."""
    replacements = {
        "ankita'": "Ankita",
        "kavya": "Kavya",
        "kavya s": "Kavya S",
        "naman": "Naman",
        "rashmeet": "Rashmeet",
        "abhishek p": "Abhishek P",
    }

    names = series.fillna("").astype(str).str.strip()
    normalized = names.str.lower().map(replacements)
    return normalized.fillna(names.str.title())


def parse_mixed_dates(series: pd.Series, default_year: int = DEFAULT_YEAR) -> pd.Series:
    """Handle dates with a year and dates like '2 Jan' where the year is missing."""
    text = series.fillna("").astype(str).str.strip()
    has_year = text.str.contains(r"\b\d{4}\b", regex=True)
    with_year = text.where(has_year, text + f" {default_year}")
    return pd.to_datetime(with_year, errors="coerce", dayfirst=True)


def load_csv(uploaded_file, default_path: Path) -> pd.DataFrame:
    if uploaded_file is not None:
        return pd.read_csv(uploaded_file)
    return pd.read_csv(default_path)


def clean_dashboard_data(raw: pd.DataFrame) -> pd.DataFrame:
    data = raw.copy()
    data = data.dropna(how="all")
    data.columns = data.columns.str.strip()

    data = data.rename(
        columns={
            "Analysts": "analyst",
            "ESG2": "esg2",
            "Themes1": "themes_handled",
            "New Themes Creation(Th2)": "new_themes_created",
            "Existing theme update(Th2)": "existing_themes_updated",
            "Other Assignment Detail": "other_assignment",
            "Total Output Time(Hours)": "hours",
            "Analyst's Comments": "analyst_comments",
            "Themes Dash Account": "themes_dash_account",
            "Call-Outs": "call_outs",
        }
    )

    expected_columns = [
        "Date",
        "analyst",
        "esg2",
        "themes_handled",
        "new_themes_created",
        "existing_themes_updated",
        "hours",
    ]
    for column in expected_columns:
        if column not in data.columns:
            data[column] = 0

    data["date"] = parse_mixed_dates(data["Date"])
    data["analyst"] = clean_name(data["analyst"])

    for column in [
        "esg2",
        "themes_handled",
        "new_themes_created",
        "existing_themes_updated",
        "hours",
    ]:
        data[column] = safe_number(data[column])

    excluded_names = {"", "Total", "Weekend Shift"}
    data = data[~data["analyst"].isin(excluded_names)]
    data = data[data["date"].notna()]

    data["team_type"] = "Dashboard Team"
    data["total_output"] = (
        data["esg2"]
        + data["themes_handled"]
        + data["new_themes_created"]
        + data["existing_themes_updated"]
    )
    data["output_per_hour"] = safe_divide(data["total_output"], data["hours"])

    return data


def clean_monitoring_data(raw: pd.DataFrame) -> pd.DataFrame:
    data = raw.copy()
    data = data.dropna(how="all")
    data = data.loc[:, ~data.columns.str.contains("^Unnamed")]
    data = data.loc[:, data.columns.astype(str).str.strip() != ""]
    data.columns = data.columns.str.strip()

    data = data.rename(
        columns={
            "Analyst": "analyst",
            "Total URL Count": "urls_screened",
            "Themes Count (New)": "new_themes",
            "Themes Count (Existing)": "existing_themes",
            "Total Themes": "total_themes",
            "Other Tasks": "other_tasks",
            "Other Tasks Time (hr)": "other_task_hours",
            "TotalOutput (hr)": "hours",
            "Productivity": "productivity_status",
        }
    )

    expected_columns = [
        "Date",
        "analyst",
        "urls_screened",
        "new_themes",
        "existing_themes",
        "total_themes",
        "hours",
        "productivity_status",
    ]
    for column in expected_columns:
        if column not in data.columns:
            data[column] = 0

    data["date"] = parse_mixed_dates(data["Date"])
    data["analyst"] = clean_name(data["analyst"])

    for column in [
        "urls_screened",
        "new_themes",
        "existing_themes",
        "total_themes",
        "hours",
    ]:
        data[column] = safe_number(data[column])

    missing_total_themes = data["total_themes"] == 0
    data.loc[missing_total_themes, "total_themes"] = (
        data.loc[missing_total_themes, "new_themes"]
        + data.loc[missing_total_themes, "existing_themes"]
    )

    excluded_names = {"", "Total", "Weekend Shift"}
    data = data[~data["analyst"].isin(excluded_names)]
    data = data[data["date"].notna()]

    data["team_type"] = "Monitoring Team"
    data["total_output"] = data["urls_screened"] + data["total_themes"]
    data["themes_per_hour"] = safe_divide(data["total_themes"], data["hours"])
    data["output_per_hour"] = safe_divide(data["total_output"], data["hours"])

    return data


def period_start(dates: pd.Series, period: str) -> pd.Series:
    if period == "Daily":
        return dates.dt.to_period("D").dt.start_time
    if period == "Weekly":
        return dates.dt.to_period("W-MON").dt.start_time
    if period == "Monthly":
        return dates.dt.to_period("M").dt.start_time
    if period == "Quarterly":
        return dates.dt.to_period("Q").dt.start_time
    if period == "Yearly":
        return dates.dt.to_period("Y").dt.start_time
    return dates.dt.to_period("D").dt.start_time


def metric_value(value, decimals: int = 0) -> str:
    if pd.isna(value):
        return "0"
    if decimals == 0:
        return f"{value:,.0f}"
    return f"{value:,.{decimals}f}"


def scalar_rate(numerator: float, denominator: float) -> float:
    return numerator / denominator if denominator else 0


def safe_divide(numerator: pd.Series, denominator: pd.Series) -> pd.Series:
    """Divide two columns while treating division by zero as zero."""
    denominator = denominator.where(denominator != 0)
    return numerator.div(denominator).fillna(0).astype(float)


def summarize_people(data: pd.DataFrame) -> pd.DataFrame:
    grouped = (
        data.groupby(["analyst", "team_type"], as_index=False)
        .agg(
            total_output=("total_output", "sum"),
            total_hours=("hours", "sum"),
            working_days=("date", "nunique"),
        )
        .sort_values("total_output", ascending=False)
    )
    grouped["output_per_hour"] = safe_divide(
        grouped["total_output"], grouped["total_hours"]
    )
    grouped["average_daily_output"] = safe_divide(
        grouped["total_output"], grouped["working_days"]
    )
    return grouped


def delivery_risk_label(data: pd.DataFrame) -> tuple[str, str]:
    if data.empty:
        return "No data", "Upload or select a date range with records."

    people = summarize_people(data)
    active_people = people[people["total_hours"] > 0]
    if active_people.empty:
        return "High", "No working hours are available for the selected period."

    team_avg = active_people["output_per_hour"].mean()
    low_people = active_people[active_people["output_per_hour"] < team_avg * 0.65]
    low_share = len(low_people) / len(active_people)

    if low_share >= 0.30:
        return "High", "Many analysts are far below the team productivity average."
    if low_share >= 0.15:
        return "Medium", "Some analysts are below the team productivity average."
    return "Low", "Most analysts are close to or above the team productivity average."


def trend_direction(data: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for analyst, person_data in data.groupby("analyst"):
        daily = (
            person_data.groupby("date", as_index=False)
            .agg(total_output=("total_output", "sum"), hours=("hours", "sum"))
            .sort_values("date")
        )
        daily["output_per_hour"] = safe_divide(daily["total_output"], daily["hours"])
        active = daily[daily["hours"] > 0]
        if len(active) < 2:
            continue
        midpoint = len(active) // 2
        first_half = active.iloc[:midpoint]["output_per_hour"].mean()
        second_half = active.iloc[midpoint:]["output_per_hour"].mean()
        change = second_half - first_half
        rows.append(
            {
                "analyst": analyst,
                "first_half": first_half,
                "second_half": second_half,
                "change": change,
                "trend": "Improving" if change > 0 else "Declining",
            }
        )
    return pd.DataFrame(rows)


def show_empty_message(message: str) -> None:
    st.info(message)


def make_overall_data(dash_df: pd.DataFrame, monitoring_df: pd.DataFrame) -> pd.DataFrame:
    standard_columns = [
        "date",
        "analyst",
        "team_type",
        "hours",
        "total_output",
        "output_per_hour",
    ]
    return pd.concat(
        [dash_df[standard_columns], monitoring_df[standard_columns]],
        ignore_index=True,
    )


with st.sidebar:
    st.header("Data files")
    dashboard_upload = st.file_uploader(
        "Upload dashboard CSV",
        type=["csv"],
        help="Leave this empty to use the CSV file already in the folder.",
    )
    monitoring_upload = st.file_uploader(
        "Upload monitoring CSV",
        type=["csv"],
        help="Leave this empty to use the CSV file already in the folder.",
    )

try:
    dashboard_raw = load_csv(dashboard_upload, DASHBOARD_FILE)
    monitoring_raw = load_csv(monitoring_upload, MONITORING_FILE)
except FileNotFoundError as error:
    st.error(f"Missing file: {error.filename}")
    st.stop()

dash_df = clean_dashboard_data(dashboard_raw)
monitoring_df = clean_monitoring_data(monitoring_raw)
overall_df = make_overall_data(dash_df, monitoring_df)

if overall_df.empty:
    st.error("No usable records were found after removing blank rows.")
    st.stop()

min_date = overall_df["date"].min().date()
max_date = overall_df["date"].max().date()

with st.sidebar:
    st.header("Filters")
    selected_team_type = st.selectbox(
        "Team Type",
        ["All", "Dashboard Team", "Monitoring Team"],
    )
    period = st.selectbox(
        "Trend period",
        ["Weekly", "Monthly", "Quarterly", "Yearly", "Daily", "Custom date range"],
    )
    selected_dates = st.date_input(
        "Date range",
        value=(min_date, max_date),
        min_value=min_date,
        max_value=max_date,
    )

if isinstance(selected_dates, tuple) and len(selected_dates) == 2:
    start_date, end_date = selected_dates
else:
    start_date = end_date = selected_dates

date_mask = (overall_df["date"].dt.date >= start_date) & (
    overall_df["date"].dt.date <= end_date
)
filtered_overall = overall_df[date_mask].copy()

dash_date_mask = (dash_df["date"].dt.date >= start_date) & (
    dash_df["date"].dt.date <= end_date
)
monitoring_date_mask = (monitoring_df["date"].dt.date >= start_date) & (
    monitoring_df["date"].dt.date <= end_date
)
filtered_dash_df = dash_df[dash_date_mask].copy()
filtered_monitoring_df = monitoring_df[monitoring_date_mask].copy()

if selected_team_type != "All":
    filtered_overall = filtered_overall[
        filtered_overall["team_type"] == selected_team_type
    ]
    if selected_team_type != "Dashboard Team":
        filtered_dash_df = filtered_dash_df.iloc[0:0].copy()
    if selected_team_type != "Monitoring Team":
        filtered_monitoring_df = filtered_monitoring_df.iloc[0:0].copy()

chart_period = "Daily" if period == "Custom date range" else period
filtered_overall["period"] = period_start(filtered_overall["date"], chart_period)
filtered_dash_df["period"] = period_start(filtered_dash_df["date"], chart_period)
filtered_monitoring_df["period"] = period_start(
    filtered_monitoring_df["date"], chart_period
)

st.title("Operations Productivity Dashboard")
st.markdown(
    '<p class="small-note">Dashboard and Monitoring teams are cleaned separately. Only common fields are combined for overall reporting.</p>',
    unsafe_allow_html=True,
)

if filtered_overall.empty:
    show_empty_message("No records found for the selected team type and date range.")
    st.stop()


st.header("Overall Summary")
total_analysts = filtered_overall["analyst"].nunique()
total_production = filtered_overall["total_output"].sum()
total_hours = filtered_overall["hours"].sum()
average_productivity = scalar_rate(total_production, total_hours)
people_summary = summarize_people(filtered_overall)
top_row = people_summary.sort_values("output_per_hour", ascending=False).head(1)
low_row = (
    people_summary[people_summary["total_hours"] > 0]
    .sort_values("output_per_hour")
    .head(1)
)
risk_label, risk_reason = delivery_risk_label(filtered_overall)

col1, col2, col3, col4 = st.columns(4)
col1.metric("Total analysts", metric_value(total_analysts))
col2.metric("Total output", metric_value(total_production))
col3.metric("Total working hours", metric_value(total_hours, 1))
col4.metric("Output per hour", f"{metric_value(average_productivity, 1)}/hr")

col5, col6, col7 = st.columns(3)
col5.metric(
    "Top performer",
    top_row.iloc[0]["analyst"] if not top_row.empty else "No data",
    f'{metric_value(top_row.iloc[0]["output_per_hour"], 1)}/hr'
    if not top_row.empty
    else None,
)
col6.metric(
    "Low performer",
    low_row.iloc[0]["analyst"] if not low_row.empty else "No data",
    f'{metric_value(low_row.iloc[0]["output_per_hour"], 1)}/hr'
    if not low_row.empty
    else None,
)
col7.metric("Delivery risk", risk_label, risk_reason)

standard_summary = (
    filtered_overall.groupby("team_type", as_index=False)
    .agg(
        analysts=("analyst", "nunique"),
        hours=("hours", "sum"),
        total_output=("total_output", "sum"),
    )
    .sort_values("team_type")
)
standard_summary["output_per_hour"] = safe_divide(
    standard_summary["total_output"], standard_summary["hours"]
)
st.dataframe(standard_summary.round(2), width="stretch", hide_index=True)
st.caption(
    "Overall summary uses only standardised fields: Date, Analyst, Team Type, Hours, Total Output, and Output per Hour."
)


st.header("Dashboard Team Analysis")
if filtered_dash_df.empty:
    show_empty_message("Dashboard Team is not selected or has no records in this date range.")
else:
    dashboard_theme_output = (
        filtered_dash_df["themes_handled"].sum()
        + filtered_dash_df["new_themes_created"].sum()
        + filtered_dash_df["existing_themes_updated"].sum()
    )
    dash_cols = st.columns(5)
    dash_cols[0].metric("Analysts", metric_value(filtered_dash_df["analyst"].nunique()))
    dash_cols[1].metric("Hours", metric_value(filtered_dash_df["hours"].sum(), 1))
    dash_cols[2].metric("ESG2 output", metric_value(filtered_dash_df["esg2"].sum()))
    dash_cols[3].metric("Theme output", metric_value(dashboard_theme_output))
    dash_cols[4].metric(
        "Output per hour",
        f"{metric_value(scalar_rate(filtered_dash_df['total_output'].sum(), filtered_dash_df['hours'].sum()), 1)}/hr",
    )

    dashboard_by_analyst = (
        filtered_dash_df.groupby("analyst", as_index=False)
        .agg(
            esg2=("esg2", "sum"),
            themes_handled=("themes_handled", "sum"),
            new_themes_created=("new_themes_created", "sum"),
            existing_themes_updated=("existing_themes_updated", "sum"),
            hours=("hours", "sum"),
            total_output=("total_output", "sum"),
        )
        .sort_values("total_output", ascending=False)
    )
    dashboard_by_analyst["theme_output"] = (
        dashboard_by_analyst["themes_handled"]
        + dashboard_by_analyst["new_themes_created"]
        + dashboard_by_analyst["existing_themes_updated"]
    )
    dashboard_by_analyst["output_per_hour"] = safe_divide(
        dashboard_by_analyst["total_output"], dashboard_by_analyst["hours"]
    )

    left, right = st.columns(2)
    with left:
        st.plotly_chart(
            px.bar(
                dashboard_by_analyst,
                x="analyst",
                y=["esg2", "theme_output"],
                title="Dashboard output by analyst: ESG2 and themes",
            ),
            use_container_width=True,
        )
    with right:
        dashboard_mix = pd.DataFrame(
            {
                "work_type": [
                    "ESG2",
                    "Themes handled",
                    "New themes created",
                    "Existing themes updated",
                ],
                "count": [
                    filtered_dash_df["esg2"].sum(),
                    filtered_dash_df["themes_handled"].sum(),
                    filtered_dash_df["new_themes_created"].sum(),
                    filtered_dash_df["existing_themes_updated"].sum(),
                ],
            }
        )
        st.plotly_chart(
            px.bar(
                dashboard_mix,
                x="work_type",
                y="count",
                text_auto=".0f",
                title="Dashboard work mix",
            ),
            use_container_width=True,
        )

    st.dataframe(dashboard_by_analyst.round(2), width="stretch", hide_index=True)


st.header("Monitoring Team Analysis")
if filtered_monitoring_df.empty:
    show_empty_message("Monitoring Team is not selected or has no records in this date range.")
else:
    mon_cols = st.columns(6)
    mon_cols[0].metric("Analysts", metric_value(filtered_monitoring_df["analyst"].nunique()))
    mon_cols[1].metric("Hours", metric_value(filtered_monitoring_df["hours"].sum(), 1))
    mon_cols[2].metric("URLs screened", metric_value(filtered_monitoring_df["urls_screened"].sum()))
    mon_cols[3].metric("New themes", metric_value(filtered_monitoring_df["new_themes"].sum()))
    mon_cols[4].metric(
        "Existing themes",
        metric_value(filtered_monitoring_df["existing_themes"].sum()),
    )
    mon_cols[5].metric(
        "Output per hour",
        f"{metric_value(scalar_rate(filtered_monitoring_df['total_output'].sum(), filtered_monitoring_df['hours'].sum()), 1)}/hr",
    )

    monitoring_by_analyst = (
        filtered_monitoring_df.groupby("analyst", as_index=False)
        .agg(
            urls_screened=("urls_screened", "sum"),
            new_themes=("new_themes", "sum"),
            existing_themes=("existing_themes", "sum"),
            total_themes=("total_themes", "sum"),
            hours=("hours", "sum"),
            total_output=("total_output", "sum"),
        )
        .sort_values("total_output", ascending=False)
    )
    monitoring_by_analyst["themes_per_hour"] = safe_divide(
        monitoring_by_analyst["total_themes"], monitoring_by_analyst["hours"]
    )
    monitoring_by_analyst["output_per_hour"] = safe_divide(
        monitoring_by_analyst["total_output"], monitoring_by_analyst["hours"]
    )

    left, right = st.columns(2)
    with left:
        st.plotly_chart(
            px.bar(
                monitoring_by_analyst,
                x="analyst",
                y="urls_screened",
                text_auto=".0f",
                title="URLs screened by analyst",
            ),
            use_container_width=True,
        )
    with right:
        st.plotly_chart(
            px.bar(
                monitoring_by_analyst,
                x="analyst",
                y=["new_themes", "existing_themes"],
                title="Monitoring themes by analyst",
            ),
            use_container_width=True,
        )

    status_counts = (
        filtered_monitoring_df["productivity_status"]
        .fillna("Not provided")
        .replace("", "Not provided")
        .value_counts()
        .reset_index()
    )
    status_counts.columns = ["productivity_status", "count"]
    st.plotly_chart(
        px.pie(
            status_counts,
            names="productivity_status",
            values="count",
            hole=0.45,
            title="Monitoring productivity status",
        ),
        use_container_width=True,
    )
    st.dataframe(monitoring_by_analyst.round(2), width="stretch", hide_index=True)


st.header("Individual Analyst Scorecard")
analyst_names = sorted(filtered_overall["analyst"].unique())
selected_analyst = st.selectbox("Choose analyst", analyst_names)
person = filtered_overall[filtered_overall["analyst"] == selected_analyst].copy()
daily_person = (
    person.groupby(["date", "team_type"], as_index=False)
    .agg(total_output=("total_output", "sum"), hours=("hours", "sum"))
    .sort_values("date")
)
daily_person["output_per_hour"] = safe_divide(
    daily_person["total_output"], daily_person["hours"]
)
working_days = daily_person[daily_person["hours"] > 0]["date"].nunique()
best_day = daily_person.sort_values("total_output", ascending=False).head(1)
lowest_day = daily_person[daily_person["total_output"] > 0].sort_values("total_output").head(1)

score1, score2, score3, score4 = st.columns(4)
score1.metric("Total output", metric_value(person["total_output"].sum()))
score2.metric(
    "Output per hour",
    f"{metric_value(scalar_rate(person['total_output'].sum(), person['hours'].sum()), 1)}/hr",
)
score3.metric("Working days", metric_value(working_days))
score4.metric(
    "Average daily output",
    metric_value(scalar_rate(person["total_output"].sum(), working_days), 1),
)

score5, score6 = st.columns(2)
score5.metric(
    "Best day",
    best_day.iloc[0]["date"].strftime("%d %b %Y") if not best_day.empty else "No data",
    metric_value(best_day.iloc[0]["total_output"]) if not best_day.empty else None,
)
score6.metric(
    "Lowest day",
    lowest_day.iloc[0]["date"].strftime("%d %b %Y") if not lowest_day.empty else "No data",
    metric_value(lowest_day.iloc[0]["total_output"]) if not lowest_day.empty else None,
)

st.plotly_chart(
    px.line(
        daily_person,
        x="date",
        y="output_per_hour",
        color="team_type",
        markers=True,
        title=f"Productivity trend for {selected_analyst}",
    ),
    use_container_width=True,
)

person_dash = filtered_dash_df[filtered_dash_df["analyst"] == selected_analyst]
person_monitoring = filtered_monitoring_df[
    filtered_monitoring_df["analyst"] == selected_analyst
]
detail_left, detail_right = st.columns(2)
with detail_left:
    st.subheader("Dashboard details")
    if person_dash.empty:
        st.write("No Dashboard Team records for this analyst in the selected view.")
    else:
        st.dataframe(
            person_dash[
                [
                    "date",
                    "esg2",
                    "themes_handled",
                    "new_themes_created",
                    "existing_themes_updated",
                    "hours",
                    "total_output",
                    "output_per_hour",
                ]
            ].sort_values("date"),
            width="stretch",
            hide_index=True,
        )
with detail_right:
    st.subheader("Monitoring details")
    if person_monitoring.empty:
        st.write("No Monitoring Team records for this analyst in the selected view.")
    else:
        st.dataframe(
            person_monitoring[
                [
                    "date",
                    "urls_screened",
                    "new_themes",
                    "existing_themes",
                    "total_themes",
                    "hours",
                    "total_output",
                    "output_per_hour",
                ]
            ].sort_values("date"),
            width="stretch",
            hide_index=True,
        )


st.header("Weekly / Monthly / Quarterly / Yearly Trends")
overall_trend = (
    filtered_overall.groupby(["period", "team_type"], as_index=False)
    .agg(total_output=("total_output", "sum"), hours=("hours", "sum"))
    .sort_values("period")
)
overall_trend["output_per_hour"] = safe_divide(
    overall_trend["total_output"], overall_trend["hours"]
)
st.plotly_chart(
    px.line(
        overall_trend,
        x="period",
        y="output_per_hour",
        color="team_type",
        markers=True,
        title=f"{chart_period} output per hour trend",
    ),
    use_container_width=True,
)

trend_left, trend_right = st.columns(2)
with trend_left:
    if filtered_dash_df.empty:
        st.write("No Dashboard Team trend available for this selection.")
    else:
        dash_trend = (
            filtered_dash_df.groupby("period", as_index=False)
            .agg(
                esg2=("esg2", "sum"),
                themes_handled=("themes_handled", "sum"),
                new_themes_created=("new_themes_created", "sum"),
                existing_themes_updated=("existing_themes_updated", "sum"),
            )
            .sort_values("period")
        )
        dash_trend["theme_output"] = (
            dash_trend["themes_handled"]
            + dash_trend["new_themes_created"]
            + dash_trend["existing_themes_updated"]
        )
        st.plotly_chart(
            px.line(
                dash_trend,
                x="period",
                y=["esg2", "theme_output"],
                markers=True,
                title=f"Dashboard Team {chart_period.lower()} trend",
            ),
            use_container_width=True,
        )

with trend_right:
    if filtered_monitoring_df.empty:
        st.write("No Monitoring Team trend available for this selection.")
    else:
        monitoring_trend = (
            filtered_monitoring_df.groupby("period", as_index=False)
            .agg(
                urls_screened=("urls_screened", "sum"),
                new_themes=("new_themes", "sum"),
                existing_themes=("existing_themes", "sum"),
            )
            .sort_values("period")
        )
        st.plotly_chart(
            px.line(
                monitoring_trend,
                x="period",
                y=["urls_screened", "new_themes", "existing_themes"],
                markers=True,
                title=f"Monitoring Team {chart_period.lower()} trend",
            ),
            use_container_width=True,
        )


st.header("Manager Insights")
insight_people = summarize_people(filtered_overall)
team_hour_average = insight_people["total_hours"].mean()
team_productivity_average = insight_people["output_per_hour"].mean()

overloaded = insight_people[
    (insight_people["total_hours"] > team_hour_average * 1.25)
    & (insight_people["total_hours"] > 0)
].sort_values("total_hours", ascending=False)

underutilised = insight_people[
    (insight_people["total_hours"] < team_hour_average * 0.65)
    & (insight_people["total_hours"] > 0)
].sort_values("total_hours")

coaching = insight_people[
    (insight_people["output_per_hour"] < team_productivity_average * 0.65)
    & (insight_people["total_hours"] > 0)
].sort_values("output_per_hour")

changes = trend_direction(filtered_overall)
improving = changes[changes["change"] > 0].sort_values("change", ascending=False)

ins1, ins2 = st.columns(2)
with ins1:
    st.subheader("Who is overloaded")
    if overloaded.empty:
        st.write("No clear overload signal in the selected period.")
    else:
        st.dataframe(
            overloaded[
                ["analyst", "team_type", "total_hours", "total_output", "output_per_hour"]
            ],
            width="stretch",
            hide_index=True,
        )

    st.subheader("Who is improving")
    if improving.empty:
        st.write("No clear improving trend yet.")
    else:
        st.dataframe(
            improving[["analyst", "first_half", "second_half", "change"]].round(2),
            width="stretch",
            hide_index=True,
        )

with ins2:
    st.subheader("Who is underutilised")
    if underutilised.empty:
        st.write("No clear underutilisation signal in the selected period.")
    else:
        st.dataframe(
            underutilised[
                ["analyst", "team_type", "total_hours", "total_output", "output_per_hour"]
            ],
            width="stretch",
            hide_index=True,
        )

    st.subheader("Who needs coaching")
    if coaching.empty:
        st.write("No clear coaching signal in the selected period.")
    else:
        st.dataframe(
            coaching[
                ["analyst", "team_type", "output_per_hour", "total_output", "total_hours"]
            ],
            width="stretch",
            hide_index=True,
        )

st.subheader("Delivery risk")
st.write(risk_reason)

with st.expander("View cleaned standardised data used in Overall Summary"):
    st.dataframe(
        filtered_overall.sort_values(["date", "team_type", "analyst"]),
        width="stretch",
        hide_index=True,
    )
