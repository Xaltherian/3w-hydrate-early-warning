# Tasks

The order I'm working in. **DONE** items are the plumbing (environment, data access, test harness, helpers); they were set up with Claude Code, an AI coding assistant, and their commits say so. Items marked **DEV** are the engineering, which I do myself. Hours are my estimates before starting.

Plumbing: about 4 hours. Engineering: about 39 hours.

## Plumbing (DONE)

- [x] **DONE** uv project on Python 3.12, ruff, pytest, GitHub Actions CI.
- [x] **DONE** `hydrate/download.py`: fetches 3W 2.0.0 from figshare, checks its SHA-256, unpacks it to `data/raw/3w` (git-ignored).
- [x] **DONE** `hydrate/load.py`: lists instances by label and source (real, simulated, hand-drawn), reads the hydrate labels from `dataset.ini`, loads an instance.
- [x] **DONE** `hydrate/inventory.py`: prints instance counts per source and per well. No interpretation.
- [x] **DONE** `hydrate/splits.py`: leave-one-well-out folds, with a test that no well is on both sides.
- [x] **DONE** `hydrate/plots.py`: instance, count and lead-time plots. No data.

## Engineering (DEV)

1. **DEV** Read the data description and decide if a fair test is possible. (3 h)
   - Read first: the 3W paper, Sci Data 13, 949 (2026); `3W_DATASET_STRUCTURE.md` in petrobras/3W.
   - Run `uv run python -m hydrate.download` then `uv run python -m hydrate.inventory`.
   - Done when: `docs/data-notes.md` says, from the counts, whether leave-one-well-out on real wells alone is workable, or whether I need the fallback in the README (train on simulated, test on real). Reasoning written out.

2. **DEV** Look at the data before modelling. (3 h)
   - Plot several real hydrate instances with `hydrate.plots.instance`, including the transient part before each event settles.
   - Done when: `docs/data-notes.md` lists which sensors each well has or lacks, what the transient looks like, and anything odd (frozen sensors, gaps).

3. **DEV** Find and cite a published hydrate-formation curve. (5 h)
   - Read first: Sloan and Koh, *Clathrate Hydrates of Natural Gases*, 3rd ed. (CRC, 2008), the chapters on hydrate formation conditions; GPSA Engineering Data Book, Section 20, on hydrate prediction.
   - Done when: the curve or correlation is in code with its citation, and `docs/hydrate-curve.md` says what gas composition it assumes and how far that is from what 3W tells me about these wells.

4. **DEV** Build the features. (6 h)
   - Distance of each pressure and temperature point to the hydrate curve, plus signal trends. Which sensors, which window lengths, how to handle missing sensors: my choices.
   - Done when: the feature code has tests, and every feature has a one-line physical reason in `docs/features.md`.

5. **DEV** Define the warning target. (3 h)
   - What counts as "before the event" and where lead time is measured from (the transient label, the steady label, or something else).
   - Read first: the label definitions in `dataset.ini` and the 3W paper.
   - Done when: the definition is written down with the reason, and coded.

6. **DEV** Choose and train a baseline model with leave-one-well-out. (6 h)
   - Read first: Roberts et al., "Cross-validation strategies for data with temporal, spatial, hierarchical, or phylogenetic structure", Ecography 40, 913-929 (2017); Kaufman et al., "Leakage in data mining", ACM TKDD 6(4) (2012).
   - Done when: every fold uses `hydrate.splits.leave_one_well_out`, no fitting step (scaling included) sees the test well, and I've said why I picked the model.

7. **DEV** Set the alarm threshold and the false-alarm budget. (4 h)
   - Decide how false alarms per day are measured (on which normal data) and what budget an operator could live with, and say where that budget comes from.
   - Done when: the threshold is chosen on training wells only, and the budget has a stated reason.

8. **DEV** Lead-time analysis. (5 h)
   - Done when: lead time against false alarms per day is reported per held-out real well, with the spread across wells, using `hydrate.plots.lead_time_vs_false_alarms`.

9. **DEV** Write Results and Limitations in the README. (4 h)
   - Done when: every number in the README comes from a run in this repo, and Limitations covers the hydrate curve's assumptions, the number of real events, and anything simulated data can't show.
