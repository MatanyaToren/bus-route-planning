# Working on this project

## Document every measurement in the journal

Every measurement and every conclusion goes into the research journal, `docs/journal/`, when it is made, without being asked. A result that is only in a chat reply or a log is not finished.

- **Write like a human, for someone who wasn't there.** Explain it the way you would to a colleague: what we wanted to know, what we did, what came out, and what it means. Short sentences are good, but each one must be clear by itself and follow from the one before. Say who or what a sentence is about. Use ordinary words and standard terms (median, correlation, scatter), and explain a term before using it. Give a number its meaning ("half of the estimates are less than 7 seconds off"). No telegram style, no coined vocabulary, no "Method/Result/Limits" forms, and say things once.
- **The user's questions about the data go in too.** When the user asks something about the data or doubts a result, the question becomes an entry (or part of one), with its answer, its measurement and its figure.
- **Each entry has** the question, how it was measured (in plain words, with a drawing where it helps), at least one figure of the result, the conclusion, what it does not show, and its status.
- **Don't mix different sections.** Measure each section by itself, and show how the sections differ, not only their average. When a section has too little data, don't borrow from other sections (no pooling, not even partial). Take a longer stretch of road there, or download more days from the past. If that isn't enough either, say that we don't know. The same care goes for units: when something is in percent or logs, check that this is fair, and give it in seconds too.
- **Everything is reproducible with code.** Every figure, every drawing and every number in the text is produced by a script in this repository, from saved results. Never paste a number or a figure by hand. Entries are written in `docs/journal/source/*.template`, with numbers taken from the results by name, and built by `analysis/journal.py`.
- **Everything says what data it ran on:** the script, the exact days, the days left out and why, the settings, and the code version. `analysis/provenance.py` records this with each result, and the journal prints it under each figure.
- **A conclusion is a condition that the code checks** (`CONCLUSIONS` in `analysis/journal.py`). When new days are added, run everything again; a conclusion that no longer holds must show.
- **Past conclusions are kept up to date.** When a later measurement corrects or replaces one, change its entry, and write what was wrong, and why, in the journal's list of corrections.

To run all measurements and build the journal: `bash analysis/run_journal.sh`.

## Reuse before writing

Never implement something without first checking whether it already exists, either in this codebase (perhaps needing a small change) or in a module that can be imported (the standard library, numpy, scipy, polars, or a package already in the project). Search the repository first (`analysis/stretches.py` holds the shared preparation of travel times: the cache, the comparison with the other buses of the half hour, the free road, congestion levels, held-out learning, the ride so far, gaps to the bus ahead). If something close exists, extend it rather than writing a second version. Two versions of the same computation drift apart, and then chapters disagree for reasons that have nothing to do with the data.
