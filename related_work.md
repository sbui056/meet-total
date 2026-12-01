# Related work (verified 2026-11-30)

Every entry below was opened and its finding checked against the source text (abstract or full text, as noted).
Findings we compare against are marked **Compare**.

## Data source

**OpenPowerlifting project.** OpenPowerlifting bulk CSV documentation, https://openpowerlifting.gitlab.io/opl-csv/bulk-csv-docs.html.
A volunteer project that transcribes official meet results from federations into one public database.
Lifters who share a name are told apart with `#n` suffixes ("John Doe #1", "John Doe #2"). `Place` is a
number or `G` (guest), `DQ` (disqualified, "could be for procedural reasons, not just failed attempts"), `DD`
(doping disqualification) or `NS` (no-show). `SBD` is "Full Power". We use the snapshot of 2026-11-28. The `LICENSE.txt` shipped with the download says "OpenPowerlifting data is
contributed to the public domain" and asks (without requiring) for attribution: "This page uses data from the
OpenPowerlifting project, https://www.openpowerlifting.org."

## Comparing totals across bodyweight

**Wilks coefficients (1984/1995).** As described in J. Marksteiner, *IPF Points – Proposed Replacement for
Wilks Coefficients*, IPF proposal presented at the 2017 IPF General Assembly,
https://www.powerlifting.sport/fileadmin/ipf/data/ipf-formula/IPF_Points_Proposal.pdf.
Wilks fit polynomials of total against bodyweight to "about 10,000 lifters from the national ranking lists from 15
or so IPF nations"; "initial calculations were completed in 1984 and repeated in 1995". Marksteiner shows Wilks
"unfairly favors certain weight classes in the Best Lifter rankings" because the lifter population and equipment
have changed since, and proposes IPF Points fit on current data.

**IPF GL Points (2020).** International Powerlifting Federation, *IPF GL Formula*,
https://www.powerlifting.sport/rules/codes/info/ipf-formula. After a 2019 evaluation found "the Formula we
implemented in 2018 is still not balanced and fair to all lifters", the IPF replaced it with GL Points, "valid with
1st May 2020" at all IPF events.

**DOTS (2019).** Created by Tim Konertz of the German federation BVDK (OpenPowerlifting docs: "The Dots formula was
created by Tim Konertz of the BVDK in 2019"). It is "drop-in compatible with the original Wilks formula" but
"built against data from drug-tested Raw lifters". Coefficients and bodyweight clamps (men 40–210 kg, women
40–150 kg) are from OpenPowerlifting's implementation,
https://gitlab.com/openpowerlifting/opl-data/-/raw/main/crates/coefficients/src/dots.rs; our `dots()` matches the
dataset's `Dots` column to 0.05 points.
**Compare:** our `dots_adjusted` baseline uses DOTS as a model ("your strength relative to bodyweight stays
fixed"), which is exactly the assumption these formulas make when ranking lifters.

## Studies of powerlifting performance (OpenPowerlifting and federation data)

**Wilf & Dunsky (2025).** O. Wilf, A. Dunsky, "Age is a poor predictor of maximal strength in competitive
powerlifters", *Kinesiology* 57(2):212–219, doi:10.26582/k.57.2.7, https://hrcak.srce.hr/file/492578 (full text read).
Uses OpenPowerlifting (accessed February 2025): 61 drug-tested lifters with results before age 40 and after 60,
3,379 entries. "Age explained a modest proportion of variance across all metrics (0.4%–15.6%)"; men's relative
strength fell 0.32% per year, deadlift 0.33% per year; declines were "steeper in men".
**Compare:** in our ablation, removing age raises validation MAE by only 0.4 kg (bodyweight: 2.7 kg), consistent
with age being a weak predictor once a lifter's history is known.

**van den Hoek et al. (2022).** D. J. van den Hoek, P. J. Owen, J. M. Garrett, R. J. Howells, J. Pearson,
J. G. Spathis, C. Latella, "What are the odds? Identifying factors related to competitive success in powerlifting",
*BMC Sports Science, Medicine and Rehabilitation* 14:110, doi:10.1186/s13102-022-00505-2,
https://pmc.ncbi.nlm.nih.gov/articles/PMC9206735 (full text read). Uses Powerlifting Australia and OpenPowerlifting,
10,599 entries from Australian raw meets 2010–2019. Winners had competed longer ("401 vs. 304 days") and more often
("3.40 vs. 2.75 competitions").
**Compare:** they predict placing at one meet; we predict the total itself, and like them find experience matters.

**Latella et al. (2020).** C. Latella, W.-P. Teo, J. Spathis, D. van den Hoek, "Long-term strength adaptation: a
15-year analysis of powerlifting athletes", *Journal of Strength and Conditioning Research* 34(9):2412–2418,
doi:10.1519/JSC.0000000000003657, https://pmc.ncbi.nlm.nih.gov/articles/PMC7448836/ (full text read).
Powerlifting Australia database 2003–2018, 1,897 raw lifters. Among men, the strongest quartile gained more slowly
than the weakest (0.102 vs 0.211 kg per day); gain rates did not differ by sex.
**Compare:** in our training examples the median change falls from +18.1 kg for the weakest quartile of previous
DOTS to +6.0 kg for the strongest.

**Latella et al. (2024).** C. Latella, D. van den Hoek, M. Wolf, P. Androulakis-Korakakis, J. P. Fisher, J. Steele,
"Using powerlifting athletes to determine strength adaptations across ages in males and females: a longitudinal
growth modelling approach", *Sports Medicine* 54(3):753–774 (online December 2023), doi:10.1007/s40279-023-01962-6
(abstract read via Europe PMC). "The greatest strength gains were in the earliest phase of PL participation
(~7.5–12.5% increase in the first year, and up to an ~20% increase after 10 years)"; "females tended to display
faster progression".
**Compare:** our change-vs-meet-number figure and the experience subgroup errors.

**Renner, van den Hoek & Csapo (2026).** A. Renner, D. van den Hoek, R. Csapo, "Long-term performance trajectories
in classic powerlifting: an exploratory analysis of 6,524 lifters with sustained competitive engagement",
*BMC Sports Science, Medicine and Rehabilitation* 18, doi:10.1186/s13102-026-01775-w,
https://research.usc.edu.au/esploro/outputs/journalArticle/Long-term-performance-trajectories-in-classic-powerlifting/991233181302621
(abstract read). IPF classic lifters with at least 10 competitions: peak performance "at approximately 27 years of
age", typically "after 4–6 years of competition participation, around the 10th competition"; annual gains "generally
declined with increasing years in sport".
**Compare:** our age curve of DOTS and diminishing gains with meet number.

**van den Hoek et al. (2024).** D. J. van den Hoek, P. L. Beaumont, A. K. van den Hoek, P. J. Owen, J. M. Garrett,
R. Buhmann, C. Latella, "Normative data for the squat, bench press and deadlift exercises in powerlifting: data from
809,986 competition entries", *Journal of Science and Medicine in Sport* 27(10):734–742,
doi:10.1016/j.jsams.2024.07.005 (abstract read via Europe PMC; data from "global drug-tested, unequipped
powerlifting competitions"). "Relative strength was greatest for young adults (18–35 years)" and declined thereafter.
**Compare:** our age curve.

## Performance progression in general

**Solberg et al. (2019).** P. A. Solberg, W. G. Hopkins, G. Paulsen, T. A. Haugen, "Peak age and performance
progression in world-class weightlifting and powerlifting athletes", *International Journal of Sports Physiology and
Performance* 14(10):1357–1363, doi:10.1123/ijspp.2019-0093 (abstract read via Europe PMC). World Championships
2003–2017: peak age 35 (SD 7) for powerlifters vs 26 (3) for weightlifters; five-year improvements before peak 12%
for powerlifters; women "possibly greater improvements than men".
**Compare:** world-class lifters peak later than the 27 reported for the broad IPF population, a reminder that our
data mixes very different levels.

## Course models applied to strength

**Koren (2009).** Y. Koren, "Collaborative filtering with temporal dynamics", *KDD '09*, Paris,
doi:10.1145/1557019.1557072 (full text read from a UCSD course copy,
https://cseweb.ucsd.edu/classes/fa17/cse291-b/reading/p447-koren.pdf). Models user and item biases that drift over
time, separating "transient effects and long term patterns".
**Compare:** our bias model is the course's rating bias model applied to the *change* in total: a global offset plus
a regularized per-lifter bias ("this lifter tends to improve faster than average").

**McAuley & Leskovec (2013).** J. McAuley, J. Leskovec, "From amateurs to connoisseurs: modeling the evolution of
user expertise through online reviews", *WWW 2013*, Rio de Janeiro, arXiv:1303.4402,
https://arxiv.org/abs/1303.4402 (full text read). Models users' "level of experience" as it grows with the number of
products consumed and shows it improves predictions.
**Compare:** we treat the number of prior meets the same way, as an experience level that changes how much a lifter
is expected to improve.
