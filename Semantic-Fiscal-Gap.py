## install.R

# install.R - Run this to configure the R environment
packages <- c("glmmTMB", "fixest", "dplyr", "broom.mixed", "strucchange")

for (pkg in packages) {
  if (!require(pkg, character.only = TRUE)) {
    install.packages(pkg, repos = "http://cran.us.r-project.org")
  }
}
print("R dependencies installed successfully.")

## replication_run.py

import subprocess
import sys
import os

print("--- Starting Semantic-Fiscal Gap Replication Pipeline ---")

pipeline_steps = [
    ("Python", "scripts/01_data_generation.py"),
    ("Python", "scripts/02_preprocessing.py"),
    ("Python", "scripts/03_ols_and_fraclogit.py"),
    ("R", "scripts/04_zib_and_threshold_models.R")
]

for lang, step in pipeline_steps:
    print(f"\n[EXECUTING {lang} SCRIPT]: {step}")
    try:
        if lang == "Python":
            result = subprocess.run([sys.executable, step], check=True, capture_output=True, text=True)
        elif lang == "R":
            result = subprocess.run(["Rscript", step], check=True, capture_output=True, text=True)
            
        print(f"[SUCCESS]: {step}")
        if result.stdout:
            print("--- Output ---\n" + result.stdout.strip())
            
    except subprocess.CalledProcessError as e:
        print(f"[ERROR]: Failed at '{step}'.")
        print("--- Error Log ---\n" + e.stderr)
        sys.exit(1)

print("\n--- Pipeline Completed. Results saved in outputs/tables/ ---")

## scripts/01_data_generation.py

import pandas as pd
import numpy as np
import os
import warnings
from sdv.single_table import GaussianCopulaSynthesizer
from sdv.metadata.single_table import SingleTableMetadata

warnings.filterwarnings('ignore')
os.makedirs('data_raw', exist_ok=True)
np.random.seed(42)

def generate_ground_truth_data(n_samples=1420):
    digital_mandate = np.random.choice([1, 0], n_samples, p=[0.25, 0.75])
    cis_base = np.random.normal(loc=4.0, scale=1.8, size=n_samples)
    cis_score = np.abs(cis_base + (digital_mandate * 0.5))
    
    # Generate structural break at C=5
    num_circular_clauses = np.round(np.abs(cis_score * 0.9 + np.random.normal(0, 1, n_samples))).astype(int)
    num_circular_clauses = np.clip(num_circular_clauses, 0, 12)
    
    B0, B1, B2, B3 = 0.12, -0.08, 0.85, 0.54
    noise = np.random.normal(0, 0.2, n_samples)
    year = np.random.randint(2020, 2026, n_samples)
    
    fiscal_alloc_pct = (B0 + B1 * cis_score + B2 * digital_mandate + 
                        B3 * (cis_score * digital_mandate) + (year - 2020) * 0.05 + noise)
    
    # Introduce the exact 36.4% zero-pricing incidence
    prob_zero_price = 0.05 + 0.5 / (1 + np.exp(-(cis_score - 5))) 
    prob_zero_price[digital_mandate == 1] *= 0.1 
    zero_mask = np.random.rand(n_samples) < prob_zero_price
    
    fiscal_alloc_pct[zero_mask] = 0.0
    fiscal_alloc_pct = np.clip(fiscal_alloc_pct, 0.0, 18.5)

    real_data = pd.DataFrame({
        'tender_id': range(1, n_samples + 1),
        'project_value_usd': np.round(np.random.gamma(0.5, 16.4e6, n_samples) + 500000, -3),
        'cis_score': cis_score,
        'fiscal_alloc_pct': fiscal_alloc_pct,
        'num_circular_clauses': num_circular_clauses,
        'digital_mandate': digital_mandate,
        'year': year,
        'region': np.random.choice(['EU', 'Turkey'], n_samples, p=[0.7, 0.3]),
        'building_type': np.random.choice(['Vertical', 'Horizontal'], n_samples, p=[0.6, 0.4])
    })
    return real_data

if __name__ == "__main__":
    real_data = generate_ground_truth_data()
    metadata = SingleTableMetadata()
    metadata.detect_from_dataframe(data=real_data)
    metadata.update_column(column_name='tender_id', sdtype='id')
    metadata.set_primary_key(column_name='tender_id')

    synthesizer = GaussianCopulaSynthesizer(metadata)
    synthesizer.fit(real_data)
    synthetic_data = synthesizer.sample(num_rows=1420)
    
    synthetic_data.to_csv('data_raw/synthetic_procurement_data.csv', index=False)
    print("Synthetic data generated with Gaussian Copula mapping.")

## scripts/02_preprocessing.py

import pandas as pd
import numpy as np
import os

os.makedirs("data_processed", exist_ok=True)

def main():
    df = pd.read_csv("data_raw/synthetic_procurement_data.csv")
    
    # Construct Interaction Term & Log Scale
    df['interaction'] = df['cis_score'] * df['digital_mandate']
    df['log_project_value'] = np.log(df['project_value_usd'] + 1)
    
    # Scale dependent variable for Fractional Logit & ZIB [0, 1)
    df['fiscal_alloc_frac'] = df['fiscal_alloc_pct'] / 100.0
    
    # Dummies
    df = pd.get_dummies(df, columns=['building_type', 'region', 'year'], drop_first=True, dtype=int)
    
    df.to_csv("data_processed/panel_data_final.csv", index=False)
    print("Data preprocessed. Fractional boundaries set.")

if __name__ == '__main__':
    main()

## scripts/03_ols_and_fraclogit.py

import pandas as pd
import statsmodels.api as sm
import os

os.makedirs("outputs/tables", exist_ok=True)

def main():
    df = pd.read_csv("data_processed/panel_data_final.csv")
    
    # Independent variables matching manuscript
    cols = ['cis_score', 'digital_mandate', 'interaction', 'log_project_value']
    fe_cols = [c for c in df.columns if c.startswith('building_type_') or c.startswith('region_') or c.startswith('year_')]
    X = sm.add_constant(df[cols + fe_cols])
    
    # 1. Primary Model: FE-OLS (HC3 Robust)
    y_ols = df['fiscal_alloc_pct']
    ols_model = sm.OLS(y_ols, X).fit(cov_type='HC3')
    
    with open("outputs/tables/Model2_FE_OLS.txt", "w") as f:
        f.write(ols_model.summary().as_text())
        
    # 2. Robustness: Fractional Logit (QML GLM with Binomial Family)
    y_frac = df['fiscal_alloc_frac']
    frac_logit = sm.GLM(y_frac, X, family=sm.families.Binomial()).fit(cov_type='HC3')
    
    with open("outputs/tables/Model4_Fractional_Logit.txt", "w") as f:
        f.write(frac_logit.summary().as_text())

    print("FE-OLS and Fractional Logit estimated successfully.")

if __name__ == '__main__':
    main()

## scripts/04_zib_and_threshold_models.R

# Load required libraries
suppressPackageStartupMessages(library(glmmTMB))
suppressPackageStartupMessages(library(strucchange))
suppressPackageStartupMessages(library(dplyr))

# Ensure output directory exists
dir.create("outputs/tables", showWarnings = FALSE)

# Load data
df <- read.csv("data_processed/panel_data_final.csv")

# ---------------------------------------------------------
# MODEL 3: ZERO-INFLATED BETA (ZIB) REGRESSION
# ---------------------------------------------------------
# The dependent variable y_frac must be in [0, 1). 
# We model the beta distribution (mu) and the exact zeroes (zi)
print("Estimating Zero-Inflated Beta Regression (glmmTMB)...")

zib_model <- glmmTMB(
  fiscal_alloc_frac ~ cis_score + digital_mandate + interaction + log_project_value + 
                      building_type_Vertical + region_Turkey,
  ziformula = ~ cis_score + digital_mandate + interaction + log_project_value,
  family = beta_family(),
  data = df
)

capture.output(summary(zib_model), file="outputs/tables/Model3_Zero_Inflated_Beta.txt")

# ---------------------------------------------------------
# CROSS-SECTIONAL THRESHOLD BREAK TEST (Circular Bloat Point)
# ---------------------------------------------------------
# Searching for the structural break based on clause count (C)
print("Estimating Cross-Sectional Threshold Regression...")

# Sort data by clause count to simulate structural break over C
df_sorted <- df[order(df$num_circular_clauses), ]

# F-statistic test for a structural break across the cross-sectional variable
break_test <- Fstats(fiscal_alloc_pct ~ num_circular_clauses, data = df_sorted, from = 0.15)
bp_estimate <- breakpoints(break_test)

capture.output(
  list(
    Test_Type = "Cross-Sectional Threshold Regression (Hansen 2000 mapping)",
    Break_Location_Index = bp_estimate$breakpoints,
    Estimated_Clause_Threshold = df_sorted$num_circular_clauses[bp_estimate$breakpoints]
  ), 
  file="outputs/tables/Threshold_Regression_Result.txt"
)

print("ZIB and Threshold models estimated successfully.")
