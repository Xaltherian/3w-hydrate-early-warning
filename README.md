# Hydrate early warning on Petrobras 3W well data

Gas hydrates are ice-like solids of water and gas. They form in production lines when pressure is high and temperature is low enough, and they can block a line completely. Operators fight them with heat, glycol or methanol injection, and by drying the gas, but all of that works better when you see a hydrate coming.

This project asks one question:

**How many minutes before an operator-labelled hydrate event can pressure and temperature signals give a warning that still holds on a well the model has never seen?**

## Data

[3W Dataset 2.0.0](https://github.com/petrobras/3W) from Petrobras: real, simulated and hand-drawn time series from offshore oil wells, with labelled undesirable events. Hydrate in the production line is one of the event classes (`HYDRATE_IN_PRODUCTION_LINE`, label 8 in `dataset/dataset.ini`; label 9 is hydrate in the service line). The dataset is described in [Scientific Data 13, 949 (2026)](https://www.nature.com/articles/s41597-026-07225-z). Data: CC BY 4.0. Petrobras's code: Apache-2.0.

## Plan

1. Pull out the hydrate instances, and keep real, simulated and hand-drawn ones apart.
2. Build features from the physics: how close each measured pressure and temperature point sits to a published hydrate-formation curve, alongside the raw signal trends.
3. Train a baseline classifier and test it **leave-one-well-out**, so no well is seen in both training and testing.
4. Report warning lead time against false alarms per day on the real wells.

## How to run

You need [uv](https://docs.astral.sh/uv/).

```
uv sync
uv run python -m hydrate.download     # about 1.8 GB from figshare, checked, unpacked to data/raw/3w
uv run python -m hydrate.inventory    # hydrate instances per source and per well
uv run pytest                         # the real-data test skips until the data is downloaded
```

The data stays out of git (`data/raw` is ignored). `--labels 0 8 9` unpacks only those label folders. What's done and what's left is in [TASKS.md](TASKS.md).

## Why the setup matters

Many public 3W models report F1 scores on random splits, where data from the same well ends up on both sides. That flatters the model. A warning is only useful if it works on a new well, and only if it comes early enough to act on, so lead time and unseen-well testing are the point here.

## Known limits, before I start

There are few real hydrate events. If that's too few for a fair test, I'll train on simulated instances, test only on real ones, and give per-well results with their uncertainty.

## Results

To be written.

## Limitations

To be written.

## Status

Started December 2026. So far this repo holds the question, the data source, the plan, and the plumbing: a checked download, a loader that keeps real, simulated and hand-drawn instances apart, and a leave-one-well-out splitter. Results and the write-up will land here as I do them; [TASKS.md](TASKS.md) has the order. No numbers appear here until they come out of a run.

## Licences

This repo's code is MIT (see LICENSE). 3W data is CC BY 4.0, by Petrobras.
