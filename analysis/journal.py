"""Builds the research journal, docs/journal/, from the saved results. Nothing here measures; every number and drawing comes from docs/journal/results.

The text is written in docs/journal/source/*.md. In it
  {{luck:now/over 3.00/log|.2f}}   a number: result file, path in it, format. `pm` gives "value ±error" of a pair
  {{=name}}                        a number worked out from results, in NUMBERS below
  ![[name]] caption                a figure, drawn by the function of that name in journal_figures.py, with its data under it
  {{holds:name}}                   the state of a conclusion: its condition in CONCLUSIONS is checked against the results
  {{days}}, {{conclusions}}        the table of days and the table of conclusions

uv run python analysis/journal.py
"""

import re
import sys
from datetime import date

import journal_figures as figures
from journal_conclusions import CONCLUSIONS, NUMBERS
from provenance import RESULTS, load_result

JOURNAL = RESULTS.parent
SOURCE = JOURNAL / "source"


def look(results, where):
    """The value at a path such as luck:now/over 3.00/log."""
    name, path = where.split(":", 1)
    v = results[name]["result"]
    for step in path.split("/"):
        v = v[int(step)] if isinstance(v, list) else v[step]
    return v


def show(v, form):
    if form.startswith("pm"):
        digits, share = form[2:].rstrip("%") or "2", form.endswith("%")
        return f"{v[0]:.{digits}%} ±{v[1] * 100:.{digits}f}" if share else f"{v[0]:.{digits}f} ±{v[1]:.{digits}f}"
    return format(v, form)


def short_days(days):
    d = sorted(date.fromisoformat(v) for v in days)
    return f"{len(d)} days, {d[0]:%-d %B} to {d[-1]:%-d %B %Y}"


def made_from(results, names):
    out = []
    for n in names:
        m = results[n]["made"]
        settings = ", ".join(f"{k.replace('_', ' ')} {v}" for k, v in m["settings"].items())
        out.append(f"[{m['script'].split('/')[-1]}](../../{m['script']}) → [{n}.json](results/{n}.json), {short_days(m['days'])} ([which](README.md#the-days)){'; ' + settings if settings else ''}; code {m['code']}, run {m['at']}")
    return "<sub>Data: " + ". ".join(out) + ". Drawn by [journal_figures.py](../../analysis/journal_figures.py).</sub>"


def day_table(results):
    f = results["foundations"]
    rows = ["| Day | Used | Source | Raw files | Fingerprint | Reports | Bus rides | Stops timed |", "|---|---|---|--:|---|--:|--:|--:|"]
    for d, v in f["result"]["days"].items():
        why = f["made"]["left_out"].get(d)
        h = v["by_hour"]
        rows.append(f"| {date.fromisoformat(d):%a %-d %b %Y} | {'no: ' + why if why else 'yes'} | {v['raw']['source']} | {v['raw']['files']:,} | `{v['raw']['sha256']}` | {v['reports']['raw_rows']:,} | {sum(h['rides']):,} | {sum(h['timed']) / sum(h['planned']):.0%} |")
    return "\n".join(rows)


def main():
    results = {p.stem: load_result(p.stem) for p in sorted(RESULTS.glob("*.json"))}
    state, problems = {}, []
    for name, (_, words, check) in CONCLUSIONS.items():
        try:
            state[name] = bool(check(results))
        except (KeyError, IndexError, TypeError) as e:
            state[name] = None
            problems.append(f"conclusion {name} could not be checked: {e!r}")
    used, where, texts = set(), {}, {}

    def conclusion(m):
        name = m[1]
        words = CONCLUSIONS[name][1]
        return f"**{ {True: 'Holds', False: 'DOES NOT HOLD', None: 'NOT CHECKED'}[state[name]]}** on these days. Checked by code: {words}."

    def picture(m):
        name, caption = m[1], m[2]
        draw, names = figures.FIGURES[name]
        used.add(name)
        fig = draw(*(results[n]["result"] for n in names))
        figures.finish(fig, JOURNAL / "figures" / f"{name}.png", [(n, results[n]["made"]) for n in names])
        return f"![{caption.split('. ')[0]}](figures/{name}.png)\n\n*{caption}*\n\n{made_from(results, names) if names else '<sub>An illustration, drawn by [journal_figures.py](../../analysis/journal_figures.py). No data in it.</sub>'}"

    def number(m):
        inside = m[1]
        try:
            if inside.startswith("="):
                return NUMBERS[inside[1:]](results)
            path, form = inside.rsplit("|", 1)
            return show(look(results, path), form)
        except (KeyError, IndexError, TypeError, ValueError) as e:
            problems.append(f"{{{{{inside}}}}}: {e!r}")
            return "⚠ MISSING"

    def table():
        rows = ["| Conclusion | State | Entry |", "|---|---|---|"]
        for name, (says, _, _) in CONCLUSIONS.items():
            rows.append(f"| {says} | {({True: 'holds', False: '**does not hold**', None: '**not checked**'})[state[name]]} | {where.get(name, '–')} |")
        return "\n".join(rows)

    (JOURNAL / "figures").mkdir(exist_ok=True)
    for p in (JOURNAL / "figures").glob("*.png"):
        p.unlink()
    for p in sorted(SOURCE.glob("*.md"), key=lambda p: (p.name == "README.md", p.name)):  # the index last, when all is known
        text = p.read_text()
        title = text.splitlines()[0].lstrip("# ")
        for name in re.findall(r"\{\{holds:(\w+)\}\}", text):
            where[name] = f"[{title}]({p.name})"
        text = text.replace("{{days}}", day_table(results) if "{{days}}" in text else "").replace("{{conclusions}}", table())
        text = re.sub(r"\{\{holds:(\w+)\}\}", conclusion, text)
        text = re.sub(r"\{\{([^{}]+)\}\}", number, text)
        text = re.sub(r"!\[\[([\w-]+)\]\] (.+)", picture, text)
        texts[p.name] = text
    for name, text in texts.items():
        (JOURNAL / name).write_text(f"<!-- Built by analysis/journal.py from source/{name}. Change that, not this. -->\n\n{text}")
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
