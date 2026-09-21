# Semantic–Fiscal Gap Replication Package

[![Python 3.9+](https://img.shields.io/badge/python-3.9+-blue.svg)](https://www.python.org/downloads/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.19290684.svg)](https://doi.org/10.5281/zenodo.19290684) 

This repository replicates the econometric analysis from the manuscript:
**"The Semantic–Fiscal Gap in Circular Procurement: A Computational Econometric Audit and Governance Framework"**

To overcome strict government Non-Disclosure Agreements (NDAs) regarding proprietary line-item public procurement pricing, this package generates a statistically engineered Synthetic Twin Dataset (N=1,420) using a Gaussian Copula model.

---

## 📊 Econometric Pipeline
This pipeline directly addresses complex non-linear data distributions (bounded fractional outcomes with a discrete mass at exact zero) by integrating Python and R:
1. **FE-OLS** (Python: `statsmodels` with HC3 robust standard errors)
2. **Fractional Logit** (Python: `statsmodels` Quasi-Maximum Likelihood GLM)
3. **Zero-Inflated Beta (ZIB)** (R: `glmmTMB` package)
4. **Cross-Sectional Threshold Regression** (R: `strucchange` / Hansen [2000] structural break)

---

## 📂 Repository Structure
```text
Semantic-Fiscal-Gap/
│
├── README.md                             # Documentation
├── requirements.txt                      # Python dependencies
├── install.R                             # R dependencies
├── replication_run.py                    # Master execution script (runs both Python & R)
│
├── data_raw/                             # Auto-generated synthetic twin data
├── data_processed/                       # Auto-generated transformed panel data
├── outputs/tables/                       # Auto-generated regression output files
│
└── scripts/
    ├── 01_data_generation.py             # Gaussian Copula synthetic data generator
    ├── 02_preprocessing.py               # Variable transformation & Interaction terms
    ├── 03_ols_and_fraclogit.py           # Python: FE-OLS and Fractional Logit models
    └── 04_zib_and_threshold_models.R     # R: Zero-Inflated Beta & Cross-sectional Threshold
```

---

## 🚀 Quick Replication Guide

You can reproduce the entire methodology—from data synthesis to the final regression tables—in three steps.

**1. Clone the repository:**
```bash
git clone https://github.com/ProjMgmt-Lab/Semantic-Fiscal-Gap.git
cd Semantic-Fiscal-Gap
```

**2. Install dependencies (Requires both Python and R):**
```bash
pip install -r requirements.txt
Rscript install.R
```

**3. Execute the master pipeline:**
```bash
python replication_run.py
```
*All final results, including the main regression outputs and structural break tests, will automatically save to the  `outputs/tables/` directory.*

---

## 📐 Primary Model Specification

The core hypothesis is evaluated via the following fixed-effects specification estimated in `03_ols_and_fraclogit.py`: 

$$
\text{Fiscal Allocation (\%)} = \beta_0 + \beta_1 (\text{CIS}) + \beta_2 (\text{Digital}) + \beta_3 (\text{CIS} \times \text{Digital}) + \gamma \bigl(\ln(\text{ProjectValue})\bigr) + \delta (\text{Type}) + \mu (\text{Region}) + \lambda (\text{Year}) + \epsilon
$$

**Variable Definitions:**
* **Dependent Variable: fiscal_alloc_pct (Percentage of BoQ allocated to circular clauses)
* **Independent Variable: cis_score (Circularity Intensity Score)
* **Moderator: digital_mandate (Binary: 1 if BIM LOD 350+ is mandated, 0 otherwise)
* **Interaction Term: interaction (β3 isolating the effect of digital verification)
* **Controls: Project scale (log_project_value) and fixed effects for building_type, region, and year.
---

## 🔗 Dependencies
This pipeline requires Python 3.9+ and utilizes the following core libraries:
 - pandas & numpy (Data manipulation)
 - statsmodels (Econometric modeling)
 - sdv (Synthetic Data Vault for Gaussian Copula generation)
 - scikit-learn (Validation metrics)

---

## 📝 Citation
If you utilize this code or the synthetic dataset in your research, please cite the accompanying paper and Zenodo repository:

```bibtex
@article{semantic,
  title={The Semantic-Fiscal Gap in Circular Procurement: A Computational Econometric Audit and Governance Framework},
    journal={Journal of Purchasing and Supply Management},
  year={2026},
  note={Under Review}
}

@dataset{dataset,
    title        = {Semantic-Fiscal Gap Replication Package: Code, Synthetic Data, and Supplementary Materials},
  month        = mar,
  year         = 2026,
  publisher    = {Zenodo},
  doi          = {10.5281/zenodo.19290684},
  url          = {[https://doi.org/10.5281/zenodo.19290684](https://doi.org/10.5281/zenodo.19290684)}
}
```

---

## ⚖️ License
This project is licensed under the **MIT License** - see the `LICENSE` file for details.
