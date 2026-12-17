# Working on this project

## Document every measurement in the journal

Every measurement and every conclusion goes into the research journal, `docs/journal/`, when it is made, without being asked. A result that is only in a chat reply or a log is not finished.

- **Be concise and to the point.** One or two short sentences each for the question, the method, the result and the limits. State a conclusion once. No repetition, no explanation of what the figure already shows.
- **Each entry has** the question, how it was measured (in plain words, with a drawing where it helps), at least one figure of the result, the conclusion, what it does not show, and its status.
- **Everything is reproducible with code.** Every figure, every drawing and every number in the text is produced by a script in this repository, from saved results. Never paste a number or a figure by hand. Entries are written in `docs/journal/source/*.template`, with numbers taken from the results by name, and built by `analysis/journal.py`.
- **Everything says what data it ran on:** the script, the exact days, the days left out and why, the settings, and the code version. `analysis/provenance.py` records this with each result, and the journal prints it under each figure.
- **A conclusion is a condition that the code checks** (`CONCLUSIONS` in `analysis/journal.py`). When new days are added, run everything again; a conclusion that no longer holds must show.
- **Past conclusions are kept up to date.** When a later measurement corrects or replaces one, change its entry, and write what was wrong, and why, in the journal's list of corrections.

To run all measurements and build the journal: `bash analysis/run_journal.sh`.
