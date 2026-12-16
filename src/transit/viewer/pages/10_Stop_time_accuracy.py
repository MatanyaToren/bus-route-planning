import polars as pl
import streamlit as st

from transit.config import operator_name
from transit.plots import error_by_report_gap, error_by_operator
from transit.schemas import HiddenReport, Ride
from transit.viewer.common import figure, load, page, pick_day, pick_modes, ride_table, show

page(
    "Stop time accuracy",
    "How wrong are our stop times? We hide a real report, estimate when the vehicle reached that place from the reports "
    "before and after it, and compare with the truth. Hiding a report doubles the time between reports, so real stop times do better than this.",
    "boxes away from zero (we are always early or late), or wide boxes where the reports are close in time.",
)
with st.sidebar:
    day = pick_day()
    modes = pick_modes()
rides = Ride.validate(load(Ride, day).filter(pl.col("mode").is_in(modes)))
hidden = HiddenReport.validate(load(HiddenReport, day).filter(pl.col("ride_id").is_in(rides["ride_id"].implode())))

with figure("By time between the reports before and after"):
    show(error_by_report_gap(hidden), "report_gap")
with figure("By operator"):
    show(error_by_operator(hidden, rides), "operator")
st.subheader("Largest errors where those reports are at most 3 minutes apart")
worst = hidden.filter(pl.col("report_gap_s") <= 180).sort(pl.col("error_s").abs(), "ride_id", "t", descending=[True, False, False]).head(200)
worst = worst.join(rides.select("ride_id", "operator_ref", "short_name"), on="ride_id", maintain_order="left")
worst = worst.with_columns(operator=pl.col("operator_ref").map_elements(operator_name, return_dtype=pl.String))
ride_table(worst.select("ride_id", "operator", "short_name", "t", pl.col("error_s", "error_m", "report_gap_s").round()), day, key="errors")
