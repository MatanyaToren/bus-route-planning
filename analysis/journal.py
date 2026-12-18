"""Builds the research journal, docs/journal/, from the saved results. Nothing here measures; every number and drawing comes from docs/journal/results.

The text is written in docs/journal/source/*.template. In it
  {{luck:now/over 3.00/log|.2f}}   a number: result file, path in it, format. `pm` gives "value ±error" of a pair, `pct` a log as a percentage
  {{=name}}                        a number worked out from results, in NUMBERS below
  ![[name]] caption                a figure, drawn by the function of that name in journal_figures.py, with its data under it
  {{holds:name}}                   a conclusion and whether it holds: text and condition are in CONCLUSIONS
  {{days}}, {{conclusions}}, {{results}}   the tables of days, of conclusions with their conditions, and of results with their settings

uv run python analysis/journal.py
"""

import math
import re
import sys
from datetime import date

import journal_figures as figures
from journal_conclusions import CONCLUSIONS, NUMBERS
from provenance import RESULTS, load_result

JOURNAL = RESULTS.parent
SOURCE = JOURNAL / "source"


def look(results, where):
    """The value at a path such as luck:now/over 3.00/log, or a setting the script ran with, such as tails:settings/least_buses."""
    name, path = where.split(":", 1)
    v = results[name]["made"] if path.startswith("settings/") else results[name]["result"]
    for step in path.split("/"):
        v = v[int(step)] if isinstance(v, list) else v[step]
    return v


def show(v, form):
    if form.startswith("pm"):
        digits, share = form[2:].rstrip("%") or "2", form.endswith("%")
        return f"{v[0]:.{digits}%} ±{v[1] * 100:.{digits}f}" if share else f"{v[0]:.{digits}f} ±{v[1]:.{digits}f}"
    return f"{math.exp(v) - 1:.0%}" if form == "pct" else format(v, form)


def short_days(days):
    d = sorted(date.fromisoformat(v) for v in days)
    return f"{len(d)} days, {d[0]:%-d %B} to {d[-1]:%-d %B %Y}"


def made_from(results, names):
    one = lambda n: f"[{n}](README.md#where-the-numbers-come-from): {short_days(results[n]['made']['days'])}, code {results[n]['made']['code']}"
    return "<sub>Data: " + " · ".join(map(one, names)) + "</sub>"


def result_table(results):
    rows = ["| Result | Script | Days | Settings | Code | Run |", "|---|---|---|---|---|---|"]
    for n, r in results.items():
        m = r["made"]
        rows.append(f"| [{n}](results/{n}.json) | [{m['script'].split('/')[-1]}](../../{m['script']}) | {short_days(m['days'])} | {', '.join(f'{k.replace("_", " ")} {v}' for k, v in m['settings'].items())} | {m['code']} | {m['at']} |")
    return "\n".join(rows)


def dropped_table(results):
    rows = ["| Day we dropped | Rides in its worst three hours | Stop times in its worst three hours |", "|---|--:|--:|"]
    for d, why in sorted(results["foundations"]["made"]["left_out"].items()):
        shares = re.findall(r"\d+%", why)
        rows.append(f"| {date.fromisoformat(d):%a %-d %b %Y}{'' if shares else f' ({why})'} | {' | '.join(f'{v} of the usual' for v in shares) or '– | –'} |")
    return "\n".join(rows)


def day_table(results):
    f = results["foundations"]
    rows = ["| Day | Used | Bus rides | Stops timed | Raw files | Fingerprint |", "|---|---|--:|--:|---|---|"]
    for d, v in f["result"]["days"].items():
        h = v["by_hour"]
        rows.append(f"| {date.fromisoformat(d):%a %-d %b %Y} | {'dropped' if d in f['made']['left_out'] else 'yes'} | {sum(h['rides']):,} | {sum(h['timed']) / sum(h['planned']):.0%} | {v['raw']['files']:,} from the {v['raw']['source']} | `{v['raw']['sha256']}` |")
    return "\n".join(rows)


def main():
    results = {p.stem: load_result(p.stem) for p in sorted(RESULTS.glob("*.json"))}
    state, problems = {}, []
    for name, (_, words, check) in CONCLUSIONS.items():
        try:
            state[name] = bool(check(results))
        except (KeyError, IndexError, TypeError, StopIteration) as e:
            state[name] = None
            problems.append(f"conclusion {name} could not be checked: {e!r}")
    used, where, texts, counted = set(), {}, {}, {}

    def conclusion(m):
        return f"> **{CONCLUSIONS[m[1]][0]}.** { {True: '✓ holds', False: '✗ DOES NOT HOLD on these days', None: '? NOT CHECKED'}[state[m[1]]]}"

    def picture(m):
        name, caption = m[1], m[2]
        draw, names = figures.FIGURES[name]
        used.add(name)
        if lacking := [n for n in names if n not in results]:
            problems.append(f"figure {name} waits for {', '.join(lacking)}")
            return f"*(Figure to come: the measurement {', '.join(lacking)} has not run yet.)*"
        try:
            fig = draw(*figures.arguments(name, results))
        except (KeyError, IndexError, TypeError) as e:
            problems.append(f"figure {name}: {e!r}")
            return f"*(Figure to come: {', '.join(names)} must be run again.)*"
        figures.finish(fig, JOURNAL / "figures" / f"{name}.png", [(n, results[n]["made"]) for n in names])
        chapter = page.split("-")[0]
        counted[page] = counted.get(page, 0) + 1
        label = f"Figure {int(chapter)}.{counted[page]}." if chapter.isdigit() else f"Figure {counted[page]}."
        return f"![{label} {caption.split('. ')[0]}](figures/{name}.png)\n\n**{label}** *{caption}*\n\n{made_from(results, names) if names else '<sub>Illustration, no data.</sub>'}"

    def number(m):
        inside = m[1]
        try:
            if inside.startswith("="):
                return NUMBERS[inside[1:]](results)
            path, form = inside.rsplit("|", 1)
            return show(look(results, path), form)
        except (KeyError, IndexError, TypeError, ValueError, StopIteration) as e:
            problems.append(f"{{{{{inside}}}}}: {e!r}")
            return "⚠ MISSING"

    def table():
        rows = ["| Conclusion | State | Condition checked by the code | Entry |", "|---|---|---|---|"]
        for name, (says, words, _) in CONCLUSIONS.items():
            rows.append(f"| {says} | {({True: '✓', False: '**✗**', None: '**?**'})[state[name]]} | {words} | {where.get(name, '–')} |")
        return "\n".join(rows)

    (JOURNAL / "figures").mkdir(exist_ok=True)
    for p in (JOURNAL / "figures").glob("*.png"):
        p.unlink()
    for p in sorted(SOURCE.glob("*.template"), key=lambda p: (p.stem == "README", p.name)):  # the index last, when all is known
        page = f"{p.stem}.md"
        text = p.read_text()
        title = text.splitlines()[0].lstrip("# ")
        for name in re.findall(r"\{\{holds:(\w+)\}\}", text):
            where[name] = f"[{title.split('.')[0]}]({page})"
        text = text.replace("{{days}}", day_table(results)).replace("{{dropped}}", dropped_table(results)).replace("{{conclusions}}", table()).replace("{{results}}", result_table(results))
        text = re.sub(r"\{\{holds:(\w+)\}\}", conclusion, text)
        text = re.sub(r"\{\{([^{}]+)\}\}", number, text)
        text = re.sub(r"!\[\[([\w-]+)\]\] (.+)", picture, text)
        texts[page] = text
    for name, text in texts.items():
        (JOURNAL / name).write_text(f"<!-- Built by analysis/journal.py from source/{name[:-3]}.template. Change that, not this. -->\n\n{text}")
    problems += [f"conclusion {n} is in no entry" for n in CONCLUSIONS if n not in where]
    problems += [f"figure {n} is in no entry" for n in figures.FIGURES if n not in used]
    print(f"{len(texts)} pages, {len(used)} figures, {sum(v is True for v in state.values())} of {len(state)} conclusions hold")
    for name, v in state.items():
        if v is False:
            print(f"  does not hold: {name}: {CONCLUSIONS[name][1]}")
    print(*(f"  PROBLEM {v}" for v in problems), sep="\n")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
