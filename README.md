# Predicting a powerlifter's next meet total

From a lifter's earlier competitions and the facts known at weigh-in, how close can we get to their squat + bench +
deadlift total at their next meet? This project builds that prediction on 1.8 million meet-to-meet examples from
[OpenPowerlifting](https://www.openpowerlifting.org), compares course models with domain baselines and gradient
boosting, and tests everything on meets from 2024 onward.

- **Notebook:** [sbui056.github.io/meet-total](https://sbui056.github.io/meet-total/) ([`workbook.html`](workbook.html))
- **Video walkthrough (22 min):** [Google Drive](https://drive.google.com/file/d/1H1FXtreJYBpa05Fq6BhIWxcEd4HQ5Ym1/view?usp=sharing)
- **Slides:** [`slides/deck.pdf`](slides/deck.pdf)
- **Related work:** [`related_work.md`](related_work.md)

Built for UCSD CSE 158/258 (Web Mining and Recommender Systems), Fall 2026, Assignment 2.

## Results

Test set: 443,697 meets from 2024-01-01 to 2026-11-22, scored once after all tuning on 2023. MAE and RMSE in kg.

| Model | MAE | RMSE | Within 2.5% |
|---|---|---|---|
| Global mean | 141.7 | 168.1 | 4.5% |
| Personal mean | 48.9 | 67.1 | 12.4% |
| Same as last meet | 30.3 | 53.2 | 31.4% |
| Last total, adjusted to today's bodyweight by DOTS | 27.7 | 47.9 | 33.5% |
| Bias model (per-lifter progression) | 27.3 | 51.6 | 38.5% |
| Linear regression / ridge | 25.8 | 43.5 | 34.9% |
| **LightGBM** | **20.9** | **36.7** | **43.7%** |

- LightGBM cuts the error of "same as last time" by 31% (paired bootstrap CI of the difference −9.4 to −9.3 kg).
  Its 10th–90th percentile models give an 80% range that covers 77.6% of test totals.
- Bodyweight change is the most useful fact at weigh-in. Leaving it out costs LightGBM 2.7 kg of validation MAE;
  leaving out age costs 0.4 kg.
- Gains shrink with experience: the median change is +22.7 kg after one meet and +6.8 kg after ten.
- A per-lifter bias adds little, even for lifters with a long record: progression is mostly shared, not personal.
- Texas high-school federations make up a third of all examples and most meets a week or two apart.

## The task

Each example is one lifter at one full-power meet after their first. Features come only from that lifter's earlier
meets (last total and lifts, best and mean total, number of meets, time since the last and first meet, bodyweight
change, last DOTS score, recent trend) plus the weigh-in facts of the meet itself (bodyweight, age, sex, equipment,
federation, drug-tested, date). The models predict the change from the last total. The split is by date: train
before 2023, validate on 2023, test from 2024 on.

## Repository

| Path | What it is |
|---|---|
| `workbook.html` | The executed notebook as a web page (served by GitHub Pages) |
| `assignment2.ipynb` | The notebook itself |
| `a2/` | The functions the notebook calls: data cleaning (`data.py`), DOTS and leak-free features (`features.py`), metrics, baselines and models (`models.py`) |
| `tests/` | Unit tests for `a2/`, including a check that no feature can see the meet being predicted |
| `results.json`, `figures/` | Every number and figure, written by the notebook |
| `slides/deck.pdf` | The slides from the video |
| `related_work.md` | Citations, each checked against the source, and the findings compared |

To run it, install `requirements.txt` (Python 3.13), then `python3 -m pytest tests`. The notebook also needs the
OpenPowerlifting CSV (about 4 million rows, not in this repo): unzip
https://openpowerlifting.gitlab.io/opl-csv/files/openpowerlifting-latest.zip into `data/`, or set `OPL_CSV` to the
CSV's path, and run the notebook (about 5 minutes on 8 cores). A newer download gives slightly different numbers.

## Data

OpenPowerlifting data is in the public domain; this project uses the snapshot of 2026-11-28. This project uses data
from the OpenPowerlifting project, https://www.openpowerlifting.org. Lifters are real people, so no table or figure
here shows a name.
