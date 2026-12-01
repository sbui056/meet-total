# Predicting a powerlifter's next meet total

[![Watch the 22-minute video walkthrough](assets/video-thumbnail.png)](https://drive.google.com/file/d/1H1FXtreJYBpa05Fq6BhIWxcEd4HQ5Ym1/view?usp=sharing)

**[Video walkthrough](https://drive.google.com/file/d/1H1FXtreJYBpa05Fq6BhIWxcEd4HQ5Ym1/view?usp=sharing)** |
**[Notebook](https://sbui056.github.io/meet-total/)** |
**[Slides (PDF)](slides/deck.pdf)** |
**[Related work](related_work.md)**

Before every competition, a powerlifter asks: what should I expect to total? The usual answer is "about the same as
last time." This project predicts a lifter's squat + bench + deadlift total at their next meet from their competition
history and the facts known at weigh-in. It uses 1.8 million meet-to-meet examples from
[OpenPowerlifting](https://www.openpowerlifting.org) and is tested on 443,697 meets from 2024 onward.

**Result:** gradient boosting cuts the error of "same as last time" by **31%**, from 30.3 kg to **20.9 kg** mean
absolute error, and gives an 80% prediction range that holds up on unseen data.

Built for UCSD CSE 158/258 (Web Mining and Recommender Systems), Fall 2026.

## Highlights

- **End-to-end pipeline on 4 million raw results:** cleaning of duplicate entries, divisions and re-listed meets,
  then leak-free features built only from each lifter's earlier meets (pandas, vectorized; about 4 seconds for
  2.6 million rows).
- **Honest evaluation:** time-based train/validation/test split, test set scored once, paired bootstrap confidence
  intervals, error by subgroup, calibration, and a feature ablation.
- **Models compared:** domain baselines (including the DOTS strength formula), linear and ridge regression, a
  per-lifter bias model from recommender systems, and LightGBM with quantile models for prediction ranges.
- **Tested:** unit tests cover the cleaning rules, the DOTS formula against OpenPowerlifting's own scores, the time split, and a
  check that no feature can see the meet being predicted.

## Results

Test set: 443,697 meets from 2024-01-01 to 2026-11-22. MAE and RMSE in kg.

| Model | MAE | RMSE | Within 2.5% of actual |
|---|---|---|---|
| Global mean | 141.7 | 168.1 | 4.5% |
| Personal mean | 48.9 | 67.1 | 12.4% |
| Same as last meet | 30.3 | 53.2 | 31.4% |
| Last total, adjusted to today's bodyweight by DOTS | 27.7 | 47.9 | 33.5% |
| Bias model (per-lifter progression) | 27.3 | 51.6 | 38.5% |
| Linear regression / ridge | 25.8 | 43.5 | 34.9% |
| **LightGBM** | **20.9** | **36.7** | **43.7%** |

What the data shows:

- **Bodyweight change is the most useful fact at weigh-in.** Leaving it out costs LightGBM 2.7 kg of validation MAE;
  leaving out age costs only 0.4 kg.
- **Gains shrink with experience:** the median change is +22.7 kg after a lifter's first meet and +6.8 kg after
  their tenth.
- **Progression is mostly shared, not personal:** a per-lifter bias barely helps, even for lifters with a long record.
- **The 80% range is close to calibrated:** it contains 77.6% of test totals.
- **A surprise in the data:** two Texas high-school federations supply a third of all examples, and most meets held a
  week or two apart.

## How it works

Each example is one lifter at one full-power meet after their first. Features come only from earlier meets (last
total and lifts, best and mean total, number of meets, time since the last and first meet, bodyweight change, last
DOTS score, recent trend), plus that meet's weigh-in facts (bodyweight, age, sex, equipment, federation, drug-tested,
date). Every model predicts the change from the last total. Data before 2023 is for training, 2023 for tuning, and
2024 onward for the final test.

## Repository

| Path | What it is |
|---|---|
| [`workbook.html`](https://sbui056.github.io/meet-total/) | The executed notebook as a web page |
| [`assignment2.ipynb`](assignment2.ipynb) | The notebook |
| [`a2/`](a2) | The functions the notebook calls: data cleaning, DOTS and features, metrics, baselines and models |
| [`tests/`](tests) | Unit tests for `a2/` |
| [`results.json`](results.json), [`figures/`](figures) | Every number and figure, written by the notebook |
| [`slides/deck.pdf`](slides/deck.pdf) | Slides from the video |
| [`related_work.md`](related_work.md) | Prior work, each citation checked against its source, and how the findings compare |

## Running it

```bash
pip install -r requirements.txt     # Python 3.13
python3 -m pytest tests
```

The notebook also needs the OpenPowerlifting CSV (about 4 million rows, not stored here). Unzip
https://openpowerlifting.gitlab.io/opl-csv/files/openpowerlifting-latest.zip into `data/`, or set `OPL_CSV` to the
CSV's path, then run `assignment2.ipynb` (about 5 minutes on 8 cores). The results above use the snapshot of
2026-11-28; a newer download gives slightly different numbers.

## Data

This project uses data from the OpenPowerlifting project, https://www.openpowerlifting.org, which is in the public
domain. Lifters are real people, so no table or figure here shows a name.
