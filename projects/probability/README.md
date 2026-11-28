# Project: inference against finite reference models

Run `dune runtest projects/probability`. Build the larger application with
`dune build chapter10/sensor_fusion.exe`. Both use `probability.ml`; there is no
separate copied filter in the application. Chapters 9 and 10 explain the operations,
likelihood semantics and continuation ownership.

| Model | Derivation of P(true) | Regression it detects |
|---|---|---|
| Observation, then irrelevant draw | `(0.5 * 0.8) / (0.5 * 0.8 + 0.5 * 0.2) = 0.8` | Multiplying the same observation again during replay |
| True finishes; false gets weight 0.25 and another draw | `0.5 / (0.5 + 0.5 * 0.25) = 0.8` | Changing active mass relative to finished mass |
| False has zero weight before another draw | `0.5 / (0.5 + 0) = 1` | Resurrecting zero-weight particles |
| All paths have zero weight | No posterior | Treating impossible evidence as a distribution |

The reference enumerator replays every finite choice prefix and only aggregates
likelihood at completed leaves. Its budget bounds attempted prefixes; exhaustion
is explicit. Likelihood weighting samples whole traces. The particle filter
replays prefixes, avoids recounting old observations and optionally resamples
active particles while preserving their total mass.

Tests compare all methods on these same models with fixed seeds and an absolute
posterior tolerance of 0.035 for 20,000 samples/particles. The reference values
are also checked analytically, so agreement between implementations alone cannot
silently establish the wrong target. A fixed-seed tolerance test catches particular
regressions; it is not a proof of statistical consistency or a universal error
bound. Finite enumeration still uses floating-point weights.

Models must be pure apart from handled choices/observations, terminating on each
explored trace, with deterministic control and support for a fixed trace. They
must not catch the interpreter's internal pause/rejection exceptions. Likelihoods
and Gaussian parameters must be finite; weights are nonnegative, sigma is positive,
and sampling supports and sample counts are nonempty/positive. Impossible evidence
returns `[]`. Continuous draws are rejected by the finite enumerator.

The current application uses short float-weight traces. Underflow, extreme density
values and accumulated rounding are outside the guarantees of `probability.ml`.
Do not interpret an underflowed total as evidence of mathematical impossibility.

## The `filtering` library (Chapter 10, Section 10.16)

`filtering` builds on `probability` without changing it:

- `Hmm`: a finite hidden-Markov model (`states`, `moves`, `likelihood`), its
  probabilistic program `model`, the exact `forward` algorithm and
  `log_evidence`, and the six-cell `corridor` with forty `readings` and four
  hundred `long_readings`.
- `Tracked`: the loop of `GParticleFilter.infer` with measurements (effective
  sample size at every pause, number of resamplings). It makes the same random
  draws as the original; `~resample_threshold:0.0` gives likelihood weighting.
- `Log_weights`: likelihood weighting with log-domain weights, normalized
  relative to the largest one.

`filtering_laws.ml` checks: `forward` against `Enumerate` on short prefixes;
`Tracked.run` against `GParticleFilter.infer` under one seed; on the forty
readings with 1000 particles and seeds 1-10, the filter within 0.1 of `forward`
(0.04 on average) while weighting is worse on every seed (above 0.3 on
average), the filter's effective sample size never below 15% and weighting's
final one below 0.5%; the seed-2024 effective sample sizes drawn in
`chapter10/figures.py`; log and plain weighting agreeing where plain weights
do not underflow, and log weighting still answering on the four hundred
readings, where every plain weight is zero; and, on the two-outcome model with
posterior 0.8, resampling with no later evidence increasing the spread of the
estimate over 200 seeds by more than half.
