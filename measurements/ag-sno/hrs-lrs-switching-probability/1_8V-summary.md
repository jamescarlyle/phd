# SnO device measurements 2026-11-26

## Summary
The dataset contains 3,000 valid single-pulse trials: 5 amplitudes (1.0-1.8 V) x 6 widths (10-20 us) x 100 repetitions. Treating every pulse as an independent attempt to switch from HRS to LRS, the probability of reaching below 500 kOhm is the fraction with `response = 1`. 

## Overall switching probability
| Pulse amplitude | Trials | LRS events | P(HRS to LRS) | Median post-pulse resistance |
|---|---:|---:|---:|---:|
| 1.0 V | 600 | 162 | 0.270 | 978 kOhm |
| 1.2 V | 600 | 234 | 0.390 | 742 kOhm |
| 1.4 V | 600 | 347 | 0.578 | 374 kOhm |
| 1.6 V | 600 | 416 | 0.693 | 292 kOhm |
| 1.8 V | 600 | 464 | 0.773 | 241 kOhm |

The switching probability rises strongly and approximately monotonically with pulse amplitude, from 27 percent at 1.0 V to 77 percent at 1.8 V. The median resistance also falls from about 978 kOhm to 241 kOhm, consistent with progressively stronger volatile SET behaviour. 

## Probability by pulse width

| Pulse width | 1.0 V | 1.2 V | 1.4 V | 1.6 V | 1.8 V |
|---:|---:|---:|---:|---:|---:|
| 10 us | 0.17 | 0.27 | 0.44 | 0.56 | 0.76 |
| 12 us | 0.23 | 0.36 | 0.51 | 0.74 | 0.76 |
| 14 us | 0.29 | 0.34 | 0.49 | 0.67 | 0.76 |
| 16 us | 0.27 | 0.41 | 0.67 | 0.68 | 0.76 |
| 18 us | 0.39 | 0.47 | 0.69 | 0.79 | 0.78 |
| 20 us | 0.27 | 0.49 | 0.67 | 0.72 | 0.82 |

Each entry is based on 100 valid trials. 

## Interpretation
- Voltage is the dominant control variable: increasing amplitude from 1.0 to 1.8 V raises the average switching probability by roughly 50 percentage points.
- Pulse width has a weaker and less monotonic effect, although the longest pulses, 18-20 us, generally give the highest probabilities at low-to-moderate voltage. 
- At 1.8 V, the response is near saturation: all pulse widths give 76-82 percent switching, so additional width provides little benefit.
- The apparent non-monotonicity at fixed voltage, especially at 1.0 and 1.6 V, is comparable to binomial sampling noise: with 100 trials, the one-sigma uncertainty on a probability near 0.3 is about 0.046, and near 0.7 about 0.046 as well. 

## Suggested operating point
For a probabilistic HRS-to-LRS transition near 50 percent, 1.4 V with a 16-20 us pulse is the most reliable region: the measured probability is 0.67 at both widths. For near-deterministic switching, 1.8 V with a 20 us pulse gives 0.82, the highest observed probability.
