# transit

Travel-time data and models for Israeli public transport, built on the vehicle snapshots and timetable files that Open Bus archives.

```
uv sync
uv run python -m transit.download --days 2026-12-02 2026-12-10   # original files (about 5 min a day)
uv run python -m transit.pipeline --days 2026-12-02 2026-12-10   # derived tables
uv run streamlit run src/transit/viewer/Overview.py                   # inspect the data
uv run pytest && uv run pyright                                  # checks
```

Every table's columns are declared in `src/transit/schemas.py`. The design is in `docs/superpowers/`.
