# BGP Risk Framework: Comprehensive Scientific & Architectural Analysis

This document provides a rigorous analysis of the **Drift-Aware Explainable Real-Time BGP Risk Scoring Framework** (Phase 3 Scientific). It dissects the system's streaming architecture, statistical foundations, scientific validations, and simulator limitations, ending with actionable roadmap recommendations for academic publication.

---

## 1. System Architecture & Data Flow

The framework is built as a pure, online statistical streaming pipeline. It operates step-by-step on sliding windows of raw BGP updates, ensuring no future data leakage occurs during feature normalization or scoring.

```mermaid
graph TD
    A["BGP Update Stream (updates)"] --> B["FeatureExtractor (src/features.py)"]
    B -->|"FeatureVector (feats)"| C["FeatureNormalizer (src/normalization.py)"]
    C -->|"NormalizedFeature (norms)"| D["DriftDetector (src/drift.py)"]
    C -->|"NormalizedFeature (norms)"| E["RiskScorer (src/risk.py)"]
    
    D -->|"DriftReport (drifts)"| F["WeightUpdater (src/risk.py)"]
    F -->|"FeatureWeights (weights)"| E
    
    E -->|"RiskScore (scores)"| G["Evaluator (src/metrics.py)"]
    
    subgraph Statistics State Engine
        H["WelfordStatsEngine (src/normalization.py)"]
    end
    
    H -->|"prev_stats (Pre-Update)"| C
    H -->|"prev_stats"| D
    B --> H
    D -->|"Drift Flags & Adaptation"| H
```

### Operational Pipeline Sequence (per time step $t$)
1. **Feature Extraction**: Updates in window $[t - \text{window}, t]$ are processed to compute 8 features per prefix.
2. **Normalization**: Feature values are normalized to z-scores using the **pre-update** stats from the previous window ($t-1$), ensuring no data leakage.
3. **Drift Detection**: Z-scores are pushed to sliding buffers. A two-sample z-test is performed between reference and recent windows.
4. **Statistical Adaptation**: If drift is flagged for a feature, the corresponding Welford stats for that (prefix, feature) undergo **gradual forgetting** (decaying sample counts and shifting the running mean).
5. **Weight Adaptation**: Global feature weights are updated multiplicatively based on drift magnitudes (Hedge algorithm) and normalized.
6. **Risk Scoring**: Risk is aggregated as $R_t = \max(0, \sum_i w_i(t) \cdot z_i(t))$.
7. **Stats Update**: The Welford states are updated with the raw feature values of the current window to serve as the baseline for step $t+1$.

---

## 2. Mathematical & Statistical Foundations

### A. Online Welford Statistics
To avoid storing historical raw feature streams, the framework utilizes **Welford's online algorithm** to compute running mean and variance incrementally. For a sequence of observations $x_1, x_2, \dots, x_n$:

$$\mu_n = \mu_{n-1} + \frac{x_n - \mu_{n-1}}{n}$$

$$M_{2,n} = M_{2,n-1} + (x_n - \mu_{n-1})(x_n - \mu_n)$$

$$\sigma_n^2 = \frac{M_{2,n}}{n}$$

Standard deviation is computed as $\sigma_n = \sqrt{\sigma_n^2}$. If the sample count is less than `min_observations`, a fallback standard deviation is used to prevent division by zero or extreme sensitivity in cold-start regimes.

### B. Statistical Adaptation (Section 6.5)
When concept drift is detected for a prefix's feature, the baseline is adapted to the new regime via a forgetting factor $\alpha \in (0, 1)$:

$$n_{\text{adapted}} = \max(1, \lfloor \alpha \cdot n \rfloor)$$

$$\mu_{\text{adapted}} = \alpha \cdot \mu + (1 - \alpha) \cdot x_{\text{new}}$$

$$M_{2,\text{adapted}} = \alpha^2 \cdot M_2$$

This reduces the effective historical sample size, making the engine more responsive to the new distribution, while centering the running mean closer to the drifted observation $x_{\text{new}}$.

### C. Concept Drift Detection (Two-Sample Z-Test)
Drift is evaluated by comparing a **recent window** ($W_{\text{rec}}$ of size $N_{\text{rec}}$) against a preceding **reference window** ($W_{\text{ref}}$ of size $N_{\text{ref}}$) drawn from the z-score buffers. The z-test statistic is:

$$Z_{\text{test}} = \frac{|\bar{X}_{\text{rec}} - \bar{X}_{\text{ref}}|}{\sqrt{\frac{s_{\text{rec}}^2}{N_{\text{rec}}} + \frac{s_{\text{ref}}^2}{N_{\text{ref}}}}}$$

Where $\bar{X}$ and $s$ are the window means and standard deviations.
* **Bonferroni Correction**: To mitigate false positives due to multiple testing (8 features × $N$ prefixes), the threshold is dynamically corrected when `bonferroni_correction` is active:
  $$\text{Threshold}_{\text{corrected}} = \text{Threshold}_{\text{base}} \cdot \ln(\text{number\_of\_features} + 1)$$

### D. Multiplicative Weight Adaptation (Hedge-Like)
Feature weights adapt dynamically to prioritize features showing active drift.
1. **Multiplicative Update**:
   $$w_i(t) = w_i(t-1) \cdot e^{\eta \cdot s_i(t)}$$
   Where $\eta$ is the learning rate and $s_i(t) = Z_{\text{test}, i}$ if feature $i$ exhibits drift, else $0.0$.
2. **Weight Decay**: To prevent runaway specialization, weights are decayed back toward the uniform prior:
   $$w_i(t) \leftarrow (1 - \lambda) \cdot w_i(t) + \lambda \cdot w_{\text{uniform}}$$
3. **Bounding and Normalization**: Weights are normalized to sum to $1.0$, and clamped to $[w_{\text{min}}, w_{\text{max}}]$ iteratively.

---

## 3. Scientific Validation & Methodology Review

Phase 3 introduces critical corrections to convert the prototype into a publication-ready platform:

| Scientific Flaw | Impact of Flaw | Phase 3 Scientific Correction |
| :--- | :--- | :--- |
| **Threshold Selection Bias** | Inflated precision, recall, and F1 estimates. | **Calibration/Test Split**: Calibration set (first 40%) optimizes F1 threshold; test set (remaining 60%) evaluates out-of-sample performance. |
| **Data Leakage in Normalization** | Underestimation of anomalies; stats adapted on data they are evaluated against. | **Pre-Update Pipeline**: Normalization and scoring use $t-1$ stats. Welford updates occur *after* scoring completes. |
| **No Baseline Comparisons** | Unable to isolate the contribution of adaptive weights and drift-aware normalization. | **Three Reference Baselines**: Implemented `static_uniform`, `batch_z` (shows future leakage), and `churn_threshold`. |
| **Single-Seed Evaluation** | Lack of uncertainty quantification; point estimates lack statistical significance. | **Multi-Seed Aggregation**: Multi-seed testing calculates mean, standard deviation, and bootstrap 95% confidence intervals. |
| **Drift Multiplicity Spikes** | Massive false positive drift alarms due to simultaneous hypothesis tests. | **Bonferroni Correction**: Logarithmic correction adjusts thresholds based on feature dimensions. |

---

## 4. Feature Taxonomy & Redundancy Analysis

The framework extracts 8 routing features:

1. **Update Churn ($C$)**: Number of update messages in the window. (Positive polarity)
2. **AS Path Entropy ($H$)**: Shannon entropy of AS paths in updates. Captures path diversity. (Positive polarity)
3. **Prefix Visibility ($V$)**: Proportion of peers announcing the prefix. (Negative polarity; loss of visibility indicates an anomaly)
4. **Origin Instability ($O$)**: Number of unique origin ASes announcing the prefix in the window. (Positive polarity)
5. **AS Path Length ($L$)**: Average length of AS paths in updates. (Absolute polarity; deviation in either direction indicates anomalies)
6. **Announcement/Withdrawal Imbalance ($A$)**: Normalized absolute difference between announcements and withdrawals. (Positive polarity)
7. **MOAS Count ($M$)**: Multi-Origin AS count. (Positive polarity)
8. **Prefix Instability ($P$)**: Number of update state transitions (Announce $\leftrightarrow$ Withdraw). (Positive polarity)

### Critical Redundancy Flag
> [warning]
> In `src/features.py:L133-134`, the feature extraction contains:
> ```python
> # MOAS Count (M) - identical to origin_instability in v1
> moas_count = origin_instability
> ```
> This creates a collinear feature pair ($M = O$), inflating the feature space to 8 variables while containing only 7 independent signals. In future iterations, $M$ should be calculated as the historical or long-window multi-origin count, rather than window-level origin AS diversity.

---

## 5. Simulator Evaluation & Critiques

The synthetic simulator (`src/simulator.py`) generates deterministic streams of updates for 5 scenarios: `normal`, `hijack`, `leak`, `outage`, and `mixed`. While useful as a control environment, it exhibits several design constraints:

### A. Temporal Rigidity
Attack starts are hard-coded wall-clock intervals (e.g., $t=1200$ for hijack). The lack of stochastic onset or ramp-up intensity makes change-point detection artificially simple, as it creates step-function shifts in statistics.

### B. Topological Fidelity Limitations
Peer visibility is simulated as `announcing_peers / num_peers` where peers are drawn i.i.d. at random. It lacks structural AS-path topology rules (like valley-free routing or peer-to-prefix bindings), meaning visibility values are noisier than in a real-world BGP routing graph.

### C. Leak and Outage Undetectability
Current baseline evaluations show an $AUC \approx 0.5$ for `leak` and `outage` scenarios.
* **Why**: The features generated by the simulator for these events do not deviate sufficiently from the normal background noise, or feature polarities do not align with the signatures.
* **Solution**: Increase simulator attack intensity (e.g., higher leak rates or larger path length extensions) and tune stats configurations.

---

## 6. Recommendations & Research Roadmap

To elevate this framework for high-tier academic journals (e.g., *IEEE/ACM Transactions on Networking* or *ACM CoNEXT*), we recommend completing the following items:

```mermaid
gantt
    title BGP Risk Framework Research Roadmap
    dateFormat  YYYY-MM-DD
    section Phase A: Statistical Rigor
    Implement DeLong Test for AUC comparisons :active, a1, 2026-07-15, 7d
    Fix MOAS feature collinearity               :a2, after a1, 5d
    section Phase B: Simulator Realism
    Add stochastic jitter to attack timing    :b1, 2026-07-25, 7d
    Implement topological peer-to-prefix rules :b2, after b1, 10d
    section Phase C: Real Data
    Acquire RouteViews / RIPE RIS raw traces   :c1, 2026-08-05, 12d
    Validate framework on historical hijacks    :c2, after c1, 14d
```

1. **DeLong Test Integration**: Implement the DeLong test to compute statistical significance ($p$-values) comparing the AUC-ROC of the adaptive framework against the `static_uniform` and `batch_z` baselines. This proves that the adaptive weighting scheme offers statistically significant improvements rather than random variation.
2. **Collinearity Resolution**: Modify `moas_count` to represent the count of unique origin ASes over a wider historical window (e.g., 24 hours), separating it from the local window's `origin_instability`.
3. **Jittered Attack Windows**: Introduce stochastic jitter to attack starts and durations in `src/simulator.py` to test the detector's robustness against variable and gradual anomaly onsets.
4. **Real-world Trace Validation**: Test the pipeline on real BGP archive files (e.g., MRT format from RouteViews or RIPE RIS) during known historical hijack events (such as the 2008 Pakistan Telecom YouTube hijack). This resolves the "synthetic data only" limitation and establishes the framework's practical utility.
5. **Prefix-Specific Weights**: Replace the global weight vector with prefix-specific weight vectors or weight ensembles. Different prefixes have different baseline behaviors; a global weight vector limits overall detection sensitivity across diverse prefix types.
