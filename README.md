# Drift-Aware Explainable Real-Time BGP Risk Scoring Framework

This repository implements a statistical, adaptive, online framework for detecting BGP (Border Gateway Protocol) routing anomalies in streaming data. It operates purely on statistical calculations (e.g., incremental Welford statistics and z-tests) to achieve high explainability and real-time concept drift adaptation, avoiding the need for complex machine learning or deep learning models.

The primary project codebase, simulator, tests, and configurations are located in the [BGP](file:///c:/Users/Chandan%20Barman/Desktop/BGP/BGP) directory.

---

## 🚀 Quick Start & How to Run

Follow these steps to set up and run the framework:

### 1. Set Up the Virtual Environment

It is recommended to run the project within a virtual environment. 

Open your terminal and navigate to the project directory:
```bash
cd BGP
```

Create a virtual environment:
```bash
python -m venv .venv
```

Activate the virtual environment:
* **Windows (Command Prompt / PowerShell)**:
  ```powershell
  .venv\Scripts\activate
  ```
* **macOS / Linux**:
  ```bash
  source .venv/bin/activate
  ```

### 2. Install Dependencies

Install the core dependencies:
```bash
pip install -r requirements.txt
```

To run metrics evaluation (which requires `scikit-learn`), generate plots (which requires `matplotlib`), export results to Excel (which requires `openpyxl`), and run tests (which requires `pytest`), install the additional dependencies:
```bash
pip install scikit-learn matplotlib openpyxl pytest
```

### 3. Run the Framework

The orchestrator script [run_all.py](file:///c:/Users/Chandan%20Barman/Desktop/BGP/BGP/run_all.py) runs the entire data generation, feature extraction, normalization, drift detection, weight adaptation, and scoring pipeline.

#### Run All Scenarios (Single Seed)
```bash
python run_all.py
```

#### Run with Ablation Baselines
To run comparison baseline detectors (`static_uniform`, `batch_z`, `churn_threshold`), add the `--baselines` flag:
```bash
python run_all.py --baselines
```

#### Run Multi-Seed Evaluation
To aggregate results across multiple random seeds with confidence intervals:
```bash
python run_all.py --seeds 42 43 44 45 46 --baselines
```

#### Run Specific Scenarios
To run only a subset of scenarios:
```bash
python run_all.py --scenarios hijack leak --seeds 42
```
*(Available scenarios: `normal`, `hijack`, `leak`, `outage`, `mixed`)*

#### Customize Threshold Calibration Fraction
By default, the framework uses the first `40%` of the data for calibration and evaluates threshold-independent metrics on the remaining `60%`. You can change this using:
```bash
python run_all.py --calibration-frac 0.5
```

### 4. Running with Real-World BGP Data

If you want to work with real-world BGP data (rather than synthetic simulator data), it is entirely possible! The core statistical and adaptive risk scoring modules are completely decoupled from the data generator.

We have provided a runner script [run_real_data.py](file:///c:/Users/Chandan%20Barman/Desktop/BGP/BGP/run_real_data.py) which handles loading real BGP data in two ways:
1. **CSV/JSON Format**: Load BGP updates from a CSV file.
2. **Binary MRT Files**: Directly parse standard binary MRT dump files (from RouteViews or RIPE RIS) using the `mrtparse` Python library.

#### A. Generate and Test with Sample CSV Data:
You can generate a sample BGP CSV dataset containing a mock origin hijack event to see how it works:
```bash
python run_real_data.py --generate-sample --csv-file real_updates_sample.csv
```

Now, run the pipeline scoring on this CSV:
```bash
python run_real_data.py --csv-file real_updates_sample.csv
```

#### B. Run on Binary MRT Files:
1. Install the MRT parser library:
   ```bash
   pip install mrtparse
   ```
2. Download a BGP update dump file from RIPE RIS (e.g. `updates.YYYYMMDD.hhmm.gz` from `data.ris.ripe.net`) or RouteViews.
3. Run the pipeline directly on the MRT file:
   ```bash
   python run_real_data.py --mrt-file path/to/mrt_update_file
   ```
Outputs will be exported in `outputs/real_data/` just like the simulator!

---

## 📝 Demonstration Script

You can run the demonstration script [demo_drift.py](file:///c:/Users/Chandan%20Barman/Desktop/BGP/BGP/demo_drift.py) to visualize how adaptive statistics, drift detection, and weight adaptation work interactively:
```bash
python demo_drift.py
```

---

## 🧪 Running Tests

The repository contains a suite of 41 unit tests covering all core modules. You can run them using:
```bash
pytest
```

---

## 📁 Repository Structure

* [BGP/](file:///c:/Users/Chandan%20Barman/Desktop/BGP/BGP) - Main project directory
  * [run_all.py](file:///c:/Users/Chandan%20Barman/Desktop/BGP/BGP/run_all.py) - Framework orchestrator
  * [demo_drift.py](file:///c:/Users/Chandan%20Barman/Desktop/BGP/BGP/demo_drift.py) - Drift adaptation demo script
  * [config.yaml](file:///c:/Users/Chandan%20Barman/Desktop/BGP/BGP/config.yaml) - Configuration file for scenario, features, drift, weights parameters
  * [requirements.txt](file:///c:/Users/Chandan%20Barman/Desktop/BGP/BGP/requirements.txt) - Python dependencies
  * [FRAMEWORK_GUIDE.md](file:///c:/Users/Chandan%20Barman/Desktop/BGP/BGP/FRAMEWORK_GUIDE.md) - Deep architectural and methodological guide
  * [PROJECT_OVERVIEW.txt](file:///c:/Users/Chandan%20Barman/Desktop/BGP/BGP/PROJECT_OVERVIEW.txt) - Core properties, algorithm, and project summary
  * [CURRENT_STATUS.txt](file:///c:/Users/Chandan%20Barman/Desktop/BGP/BGP/CURRENT_STATUS.txt) - Completion status, test coverage, and limitations
  * [src/](file:///c:/Users/Chandan%20Barman/Desktop/BGP/BGP/src) - Core source modules
    * [contracts.py](file:///c:/Users/Chandan%20Barman/Desktop/BGP/BGP/src/contracts.py) - Frozen dataclasses and custom exceptions
    * [simulator.py](file:///c:/Users/Chandan%20Barman/Desktop/BGP/BGP/src/simulator.py) - Deterministic synthetic BGP updates generator
    * [features.py](file:///c:/Users/Chandan%20Barman/Desktop/BGP/BGP/src/features.py) - Feature extraction engine
    * [normalization.py](file:///c:/Users/Chandan%20Barman/Desktop/BGP/BGP/src/normalization.py) - Welford stats and z-score normalization
    * [drift.py](file:///c:/Users/Chandan%20Barman/Desktop/BGP/BGP/src/drift.py) - Two-sample z-test drift detector
    * [risk.py](file:///c:/Users/Chandan%20Barman/Desktop/BGP/BGP/src/risk.py) - Weight adaptation and explainable risk scoring
    * [metrics.py](file:///c:/Users/Chandan%20Barman/Desktop/BGP/BGP/src/metrics.py) - Validation metrics (AUC-ROC, AUC-PR, F1, delay)
    * [plots.py](file:///c:/Users/Chandan%20Barman/Desktop/BGP/BGP/src/plots.py) - 11 publication-quality matplotlib plots
    * [exports.py](file:///c:/Users/Chandan%20Barman/Desktop/BGP/BGP/src/exports.py) - Excel workbook compile and CSV exporter
    * [baselines.py](file:///c:/Users/Chandan%20Barman/Desktop/BGP/BGP/src/baselines.py) - 3 reference baseline detectors
  * [tests/](file:///c:/Users/Chandan%20Barman/Desktop/BGP/BGP/tests) - Unit test suite
  * `outputs/` - Generated results directory (created automatically on execution)
    * `csv/` - Metric and score CSVs per scenario/seed
    * `figures/` - Generated charts (PNG/PDF)
    * `reports/` - Detailed `results.xlsx` sheet and reproducibility metadata

---

## 📊 Core Algorithm

For each window step $t$:
1. **Feature Extraction**: Extracts 8 BGP routing features (e.g. churn, path length, MOAS count) per prefix.
2. **Online Normalization**: Dynamically updates rolling mean and standard deviation per (prefix, feature) using **incremental Welford statistics** before normalization (preventing data leakage).
3. **Drift Detection**: Performs a two-sample z-test between recent and reference normalized score buffers to identify concept drift.
4. **Adaptive Scaling**: Adapts statistics when drift is detected (gradual forgetting).
5. **Adaptive Weighting**: Dynamically adapts feature weights using multiplicative weight updates based on drift severity.
6. **Scoring**: Calculates the final risk score as a weighted sum of normalized anomalies:
   $$R_t = \max\left(0, \sum_{i} w_i(t) \cdot z_i(t)\right)$$

For more in-depth scientific details, check out [FRAMEWORK_GUIDE.md](file:///c:/Users/Chandan%20Barman/Desktop/BGP/BGP/FRAMEWORK_GUIDE.md).
