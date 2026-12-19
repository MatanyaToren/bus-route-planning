"""What moved in the journal between two sets of saved results: every conclusion whose state changed, and every number quoted in the text
that changed by more than a tenth of itself. Use it after running on more days, or after changing a definition, to find the entries to
look at and the rows for the list of corrections.

uv run python analysis/compare_results.py <commit>              the results saved in that commit, against those on disk
uv run python analysis/compare_results.py <commit> <commit>     two commits
"""

import json
import re
import subprocess
import sys

from journal import SOURCE, look, show
from journal_conclusions import CONCLUSIONS, NUMBERS
from provenance import RESULTS, load_result

from transit.config import PROJECT_DIR

NOT_THERE = (KeyError, IndexError, TypeError, ValueError, StopIteration, ZeroDivisionError)


def saved_in(commit):
    git = lambda *a: subprocess.run(["git", *a], cwd=PROJECT_DIR, capture_output=True, text=True, check=True).stdout
    folder = RESULTS.relative_to(PROJECT_DIR)
    return {p.split("/")[-1][:-5]: json.loads(git("show", f"{commit}:{p}")) for p in git("ls-tree", "--name-only", commit, f"{folder}/").split() if p.endswith(".json")}


def value(f, results):
    try:
        return f(results)
    except NOT_THERE:
        return None


def first_number(text):
    found = re.search(r"-?[\d,]*\.?\d+", text or "")
    return float(found[0].replace(",", "")) if found else None


def main():
    before = saved_in(sys.argv[1])
    after = saved_in(sys.argv[2]) if len(sys.argv) > 2 else {p.stem: load_result(p.stem) for p in sorted(RESULTS.glob("*.json"))}
    for n in sorted(before.keys() | after.keys()):
        a, b = (f"{len(r[n]['made']['days'])} days, code {r[n]['made']['code']}" if n in r else "none" for r in (before, after))
        print(f"{'same   ' if a == b else 'changed'} {n}: {a} -> {b}")
    print("\nconclusions whose state changed")
    for name, (says, _, check) in CONCLUSIONS.items():
        a, b = (None if (v := value(check, r)) is None else bool(v) for r in (before, after))
        if a != b:
            print(f"  {name}: {a} -> {b}   {says}")
    print("\nnumbers in the text that moved by more than a tenth")
    for p in sorted(SOURCE.glob("*.template")):
        for inside in dict.fromkeys(re.findall(r"\{\{([^{}]+[|=][^{}]*|=\w+)\}\}", p.read_text())):
            f = NUMBERS.get(inside[1:]) if inside.startswith("=") else (lambda r, i=inside: show(look(r, i.rsplit("|", 1)[0]), i.rsplit("|", 1)[1]))
            a, b = (value(f, r) if f else None for r in (before, after))
            x, y = first_number(a), first_number(b)
            if a != b and (x is None or y is None or abs(y - x) > 0.1 * max(abs(x), abs(y))):
                print(f"  {p.stem} {inside}: {a} -> {b}")


if __name__ == "__main__":
    main()
