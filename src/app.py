# app.py
import streamlit as st
import polars as pl
import altair as alt
from clients import get_bear_lake_client
import datetime as dt
import bear_lake as bl


def get_portfolio_history(start: dt.date, end: dt.date) -> pl.DataFrame:
    bear_lake_client = get_bear_lake_client()
    return bear_lake_client.query(
        bl.table("portfolio_history")
        .filter(pl.col("timestamp").is_between(start, end))
        .sort("timestamp")
        .with_columns(
            pl.col("timestamp").dt.convert_time_zone("America/New_York"),
            pl.col("daily_values").pct_change().fill_null(0).alias("return"),
        )
        .with_columns(
            pl.col("return").add(1).cum_prod().sub(1).alias("cumulative_return")
        )
        .select(
            "timestamp",
            pl.col("daily_values").alias("value"),
            pl.col("return"),
            pl.col("cumulative_return"),
        )
    )


# Hardcoded dates for testing
start_date = dt.date(2026, 1, 5)
end_date = dt.date.today()

st.title("Portfolio Performance")
st.markdown(f"**Period:** {start_date.strftime('%B %d, %Y')} - {end_date.strftime('%B %d, %Y')}")

data = get_portfolio_history(start=start_date, end=end_date)

# Create a selection that chooses the nearest point & selects based on x-value
nearest = alt.selection_point(nearest=True, on='mouseover', fields=['timestamp'], empty=True)

# The basic line chart
line = (
    alt.Chart(data)
    .mark_line(strokeWidth=2)
    .encode(
        x=alt.X("timestamp:T", title=""),
        y=alt.Y("cumulative_return:Q", title="Cumulative Return (%)")
    )
)

# Transparent selectors across the chart to capture mouse events
selectors = (
    alt.Chart(data)
    .mark_point()
    .encode(
        x='timestamp:T',
        opacity=alt.value(0),
        tooltip=[
            alt.Tooltip("timestamp:T", title="Time", format="%Y-%m-%d %H:%M:%S"),
            alt.Tooltip("cumulative_return:Q", title="Cumulative Return (%)", format=".2%")
        ]
    )
    .add_params(nearest)
)

# Draw points on the line for selected time
points = line.mark_point().encode(
    opacity=alt.condition(nearest, alt.value(1), alt.value(0))
)

# Draw a vertical rule at the selection
rules = (
    alt.Chart(data)
    .mark_rule(color='gray')
    .encode(
        x='timestamp:T',
        opacity=alt.condition(nearest, alt.value(0.5), alt.value(0))
    )
    .transform_filter(nearest)
)

# Combine all layers
chart = (
    alt.layer(line, selectors, points, rules)
)

st.altair_chart(chart)