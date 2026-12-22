# transit

Travel-time data and models for Israeli public transport, built on the vehicle snapshots and timetable files that Open Bus archives.

```
uv sync
uv run python -m transit.download --days 2026-12-02 2026-12-10   # original files (about 5 min a day)
uv run python -m transit.history --days 2026-11-24              # the same for days older than a week (about 45 min a day)
uv run python -m transit.pipeline --days 2026-12-02 2026-12-10   # derived tables
uv run streamlit run src/transit/viewer/Overview.py                   # inspect the data
uv run pytest && uv run pyright                                  # checks
```

Every table's columns are declared in `src/transit/schemas.py`. The design is in `docs/superpowers/`. What the data has shown so far is in the [research journal](docs/journal/README.md), and the scripts behind it are in `analysis/`.

## Where the data comes from

All the data comes from [Open Bus](https://open-bus-stride-api.hasadna.org.il/docs), a volunteer project of [the Public Knowledge Workshop (Hasadna)](https://www.hasadna.org.il). Israel's Ministry of Transport publishes where every bus is (the SIRI feed, live only) and the timetables (GTFS). Open Bus records both, keeps the archive, and makes it free for anyone to use: the vehicle snapshots from `open-bus-siri-requester.hasadna.org.il`, the older days from the Stride API, and the daily timetables from its public GTFS archive. Without their work there would be no history of bus positions to study. Their servers are run by volunteers, so the download scripts go slowly and keep what they fetched.

