"""The heading and explanation the viewer shows for each table column."""

import polars as pl
import streamlit as st
from streamlit.elements.lib.column_types import ColumnConfig

COLUMNS: dict[str, tuple[str, str]] = {
    "ride_id": ("Ride id", "Our own id for the ride."),
    "mode": ("Mode", ""),
    "operator": ("Operator", ""),
    "short_name": ("Line", "The line number passengers see."),
    "long_name": ("Route", "First and last stop of the line, from the timetable."),
    "rides_timed": ("Rides timed", "Rides with a reliable time at both ends of the stretch."),
    "median_min": ("Median travel time, min", "Over all its rides here, whatever the hour."),
    "against_others": ("Against other lines", "Its travel time divided by the other lines' median in the same hour of the same day: 1.10 means 10% slower. Empty when no other line was timed in the same hours."),
    "rides": ("Rides", "Rides seen that day."),
    "start_hour": ("Start hour", "Local hour the ride was planned to start."),
    "has_timetable": ("In the timetable", "Whether the ride's line is in that day's timetable."),
    "with_timetable": ("In the timetable", "Share of rides whose line is in that day's timetable."),
    "raw_rows": ("Raw rows", "Rows in the original files, repeated reports included."),
    "repeated_rows": ("Repeated rows", "The same report stored again because no newer one had arrived. Removed."),
    "share_repeated": ("Repeated rows", "Share of raw rows that repeat a report already seen. Removed."),
    "unusable_rows": ("Unusable rows", "Removed: wrong clock, bad coordinates, far in time from the rest of the ride, or a line that is not in the timetable."),
    "used_reports": ("Reports used", "Different reports within 50 m of the official route."),
    "off_route_reports": ("Reports off the route", "Reports over 50 m from the official route. Not used for stop times."),
    "share_off_route": ("Reports off the route", "Share of reports over 50 m from the official route."),
    "median_report_gap_s": ("Typical time between reports, s", "Median time from one report of a ride to its next."),
    "max_report_gap_s": ("Longest time between reports, s", "Longest time from one report of the ride to its next, on or off the route."),
    "stops_planned": ("Stops in the timetable", "For buses, only stops inside the study area."),
    "stops_timed": ("Stops timed", "Stops with a reliable time: reports on both sides of it, at most 10 minutes apart, and no detour between them."),
    "share_timed": ("Stops timed", "Share of timetable stops with a reliable time. For buses, only stops inside the study area."),
    "t": ("Reported at", "Local time the vehicle says the report was measured."),
    "from_road_m": ("Distance from the route, m", "Straight distance from the report to the official route."),
    "along_road_m": ("Distance along the route, m", "From the first stop, along the official route."),
    "vehicle_counter_m": ("Vehicle's own distance, m", "What the vehicle says it has driven. Not used."),
    "location_id": ("Report id", "Our own id for the raw row."),
    "lat": ("Latitude", ""),
    "lon": ("Longitude", ""),
    "velocity": ("Speed the vehicle reported", "As received. Not used."),
    "action": ("What cleaning decided", ""),
    "stop_sequence": ("Stop number", "Position of the stop on the line, from the timetable."),
    "stop_code": ("Stop code", "The number on the sign at the stop."),
    "stop_name": ("Stop", ""),
    "stop_time": ("Stop time", "Estimated local time of arriving at the stop. At the first stop, of leaving it."),
    "stop_report_gap_s": ("Between reports around it, s", "Time between the last report before the stop time and the first after it. The stop time is estimated between them."),
    "status": ("Result", "Whether the stop got a reliable time, and if not, why."),
    "error_s": ("Time error, s", "Estimated minus true time of reaching the hidden report's place."),
    "error_m": ("Distance error, m", "Estimated minus true distance along the route at the moment of the hidden report."),
    "report_gap_s": ("Between reports before and after, s", "Time between the reports on either side of the hidden one."),
    "from_sequence": ("From stop number", "Position of the first stop on the line."),
    "from_code": ("From stop code", "The number on the sign at the first stop."),
    "to_code": ("To stop code", "The number on the sign at the next stop."),
    "road_length_m": ("Distance between the stops, m", "Along the official route."),
    "travel_s": ("Travel time, s", "From arriving at one stop to arriving at the next. From the first stop of a ride, from leaving it."),
    "max_stop_report_gap_s": ("Between reports at either stop, s", "Time between the two reports around either stop time, whichever is longer."),
    "speed_kmh": ("Speed, km/h", "Distance between the stops divided by the travel time."),
}
PERCENT = {"with_timetable", "share_repeated", "share_off_route", "share_timed"}


def headings(table: pl.DataFrame) -> dict[str, ColumnConfig]:
    """Column settings for st.dataframe. A column without a heading is an error, so no raw name is ever shown."""
    shown: dict[str, ColumnConfig] = {}
    for name, dtype in table.schema.items():
        label, explanation = COLUMNS[name]
        if name in PERCENT:
            shown[name] = st.column_config.NumberColumn(label, help=explanation or None, format="percent")
        elif name in ("median_min", "against_others"):
            shown[name] = st.column_config.NumberColumn(label, help=explanation or None, format="%.1f" if name == "median_min" else "%.2f")
        elif dtype.is_float() and name not in ("lat", "lon"):
            shown[name] = st.column_config.NumberColumn(label, help=explanation or None, format="%.0f")
        else:
            shown[name] = st.column_config.Column(label, help=explanation or None)
    return shown
