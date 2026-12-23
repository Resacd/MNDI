# Morphological Network Disruption Index (MNDI)

Analysis code for *A Network-Based Biomarker of Morphological Disruption Associated with Breast Cancer Malignancy*.

The primary analysis uses the Wisconsin Diagnostic Breast Cancer dataset (WDBC). Separate workflows evaluate the same framework on fine-needle aspiration cytology (FNAC) and BreaKHis histology. Each cohort has its own benign reference.

The repository contains scripts, environment specifications and verification tools. The download scripts retrieve the source data from the providers listed below. Images, patient records and model weights are excluded. Use the data under each provider's terms.

## Start with WDBC

Open a terminal in the repository root, alongside this README. On Windows, use Python 3.10 and Command Prompt.

~~~bat
py -3.10 -m venv .venv
.venv\Scripts\activate.bat
python -m pip install -r requirements.txt
python verify.py
python reproduce.py wdbc-core
python verify.py wdbc-core
~~~

On Linux or macOS, create an environment with `python3 -m venv .venv` and activate it with `source .venv/bin/activate`. Then run the last four commands above. For the specific Python 3.12.16 CPU environment used to check numerical results, substitute `requirements-tested.txt` for `requirements.txt`. These pins identify the direct analysis dependencies in that rerun. The original Windows workflow used Python 3.10.0.

The core command retrieves or verifies the UCI archive, prepares the ten unscaled mean features, computes out-of-fold scores and estimates sensitivity and specificity using nested threshold selection. It runs Steps 01, 02, 03 and 07. No GPU is needed.

For all WDBC comparisons, sensitivity analyses and supporting displays, run the commands below. The full command includes the core steps. The separate screen task checks alternative data sources and requires Step 01.

~~~text
python reproduce.py wdbc
python verify.py wdbc
python reproduce.py screen
~~~

Step 06 fits 500-tree random forests serially. To reuse complete matching Step 06 checkpoints after interruption, run `python reproduce.py wdbc --resume`. To run only the additional reconstructions after Step 03, use `python reproduce.py additional`. To view commands without starting an analysis, use `python reproduce.py --help`.

## Files and storage

- The Windows configuration uses `F:\WI BC` for source data and processed image files and `E:\WI BC\Results` for numerical outputs, figures and logs. Use real drive letters and regular directories. For WDBC only, alternate directories on those respective drives can be passed with `--data` and `--results`. Pass the same results root to the verifier. The full image scripts use the exact Windows paths above.
- On other systems WDBC and table-only workflows default to `local/data` and `local/results` in this folder. For example, use `python reproduce.py wdbc-core --data /path/to/data --results /path/to/results` followed by `python verify.py wdbc-core --results /path/to/results`.
- Use a dedicated project folder. Repeated runs can replace prior generated reports in the same results directory. Back up prior results first. Running the launcher from another folder does not change the default Windows output locations. Run one instance at a time. Steps 06, 15 and 19 include source code in their checkpoint keys. Even documentation edits can trigger a fresh run.
- To run scripts individually, keep the files together in `Code/` and follow the step order in the table below.
- `python verify.py` checks SHA-256 digests of the distribution. It does not start an analysis. With a task name it also checks regenerated numerical outputs. Numerical checks allow small rounding differences. If a check fails, inspect the source checksums, software versions and run records before interpreting the output.

## Data and analysis routes

| Source | Steps | Purpose |
|---|---|---|
| [UCI Wisconsin Diagnostic Breast Cancer](https://doi.org/10.24432/C5DW2B) | 01, 02, 03, 04, 06, 07, 08, 21 | Main analysis of 569 records, 357 benign and 212 malignant |
| [UCI Original](https://archive.ics.uci.edu/dataset/15/) and [UCI Prognostic](https://archive.ics.uci.edu/dataset/16/) plus FNAC metadata | 05 | Compatibility and overlap checks only |
| [Multicenter FNAC release](https://doi.org/10.5281/zenodo.20763900) | 10–16 | Cytology categories C2 and C5 using a separately fitted reference |
| [UFPR BreaKHis](https://web.inf.ufpr.br/vri/databases/breast-cancer-histopathological-database-breakhis/) | 09, 17–20 | Exploratory 400× histology analysis by reconciled case code |

WDBC uses repeated stratified five-fold cross-validation with ten repetitions. Step 03 reconstructs splits with seed 42 because the earlier fold identifiers were unavailable. Subsequent comparisons reuse those assignments. Training rows determine feature scales. Benign training observations determine each two-dimensional reference and Ledoit–Wolf covariance. For each held-out observation the index averages the square roots of the 45 squared Mahalanobis distances. The edges quantify statistical deviations.

Use Step 07 for threshold-based results. It selects a separate Youden cutoff on inner validation scores for each outer training set. The pooled cutoff in the Step 03 exploratory summary is historical. The median of the 50 training cutoffs describes the distribution and is not a fixed clinical threshold. Step 07 resamples patients within diagnosis 10,000 times with predictions and cutoffs held fixed. Repeat SD describes split variability.

## Running the image pipelines

Use a Windows installation with Tk support, sufficient space for archives, extracted images and masks, and a filesystem supporting files above 4 GB. Only run the following commands to download and process the large datasets. Use a separate environment for imaging. The recorded configuration used Cellpose 4.2.1.1 with cpsam_v2 and PyTorch 2.5.1+cu121. The first command below targets that CUDA build. Use a compatible PyTorch build for your hardware. The scripts report device and model information. GPU and library differences can change object boundaries and counts.

~~~bat
python -m pip install torch==2.5.1 --index-url https://download.pytorch.org/whl/cu121
python -m pip install -r requirements-imaging.txt
python reproduce.py fnac
python verify.py fnac
python reproduce.py breakhis
python verify.py breakhis
~~~

**FNAC.** Step 10 downloads the metadata, whole-slide manifest, GeoJSON and patch archives. Step 11 checks linkage and preserves five unmatched images separately. Step 12 runs the 24-patient pilot and loads the named Cellpose model from the local cache or through Cellpose. In Step 13 choose **No** at the optional manual tracing prompt to follow the reported automated audit. Step 14 measures agreement between two input representations. No manually annotated accuracy result is implied. Step 15 omits C1 patches, reserves pilot patients, and computes object, patch, slide and patient features. The expected analysis includes 6,161 patches and 256 patients. Step 16 evaluates C2 versus C5 cytology, including site, stain and minimum-object sensitivity analyses.

**BreaKHis.** Step 09 retrieves the UFPR archive. Step 17 inventories the BreaKHis data and local project Code and Results folders for earlier processing records and verifies 1,820 source images. Historical discrepancies in its audit refer to the earlier cohort. Step 18 checks repeated pixel arrays and forms 1,794 unique images across 81 case codes. Step 19 requires the cached cpsam_v2 file from Step 12 or the same trusted model in `F:\WI BC\BreaKHis\models`. It generates segmentation masks, candidate measurements and review images. The 20-object criterion retains 1,464 images and all 81 codes. The separate exclusion of code 14-13412 leaves 1,462 eligible images and 80 codes. Step 20 selects the latest completed Step 19 directory and checks its six report hashes. The image count sensitivity analysis does not estimate segmentation accuracy.

The two image analyses use separately derived features and cohort-specific reference fits. Neither applies a locked WDBC reference to an independent series of identical measurements.

### Starting from existing feature reports

Use complete unmodified Step 15 or Step 19 report directories. On Windows, supply locations on E:. Replace the example locations below with actual directories.

~~~text
python reproduce.py fnac-tables --input-dir "E:\WI BC\Results\15_FNAC_segmentation_features"
python reproduce.py breakhis-tables --input-dir "E:\WI BC\Results\19_BreaKHis_segmentation_features\YYYYMMDD_HHMMSS_ffffff"
~~~

On other platforms use local directory paths. These commands require only the base environment. Include the run.json receipt when available. Without it, the scripts perform internal consistency checks on the tables but cannot verify their provenance against a saved receipt. For a moved Step 19 review folder, call Step 20 directly with `--input-dir`, `--output-dir` (an empty or new directory) and `--review-dir` (parent of originals and overlays). On Windows the review folder must remain inside the Step 19 processed tree on F:.

## Figures and tables

Tables and plots are saved in the numbered results directories. Step 20 uses a timestamped subdirectory. Plots are exported as PNG and PDF.

| Manuscript item | Step | Main output |
|---|---|---|
| Cohort and index summaries | 02, 03 | qc_summary.json, MNDI_summary.json, patient_MNDI.csv, patient_pairs.csv |
| Figure 1 | 03, 21 | examples.csv and F1_reconstruction |
| Figure 2 | 07 | Figure_2_MNDI, performance.csv, outer_thresholds.csv |
| Figure 3 | 04 | MNDI_comparison and comparison.csv |
| Figure 4 and classifier comparisons | 06 | RF_incremental_value, model_summary.csv and paired_AUROC.csv |
| Figure 5 | 03, 21 | edge_effects.csv, F5_reconstruction and F5_top_pairs |
| Figure 6 | 08 | MNDI_feature_redundancy, collinearity.csv, sensitivity.csv and pair_decomposition.csv |
| Figure 7 | 03, 21 | repeat_stability.csv and F7_reconstruction |
| Figure 8 | 21 | reference_draws.csv, reference_summary.csv and F8_reconstruction |
| Figure 9 | 16 | FNAC_MNDI, performance.csv and sensitivity_analyses.csv |
| Supplementary Tables S1 and S2 | 20 | Table_S1.csv and Table_S2.csv |
| Supplementary Figures S2 and S3 | 20 | Figure_S2_retention and Figure_S3_MNDI |
| Supplementary Figure S4 | 19, 20 | Figure_S4_review using original and overlay PNGs from Step 19 |

### Reconstructed figures

The original rendering scripts for Figures 1, 5, 7 and 8 were unavailable. Step 21 creates new displays based on the Step 03 data. It chooses the lower central score in each ordered diagnostic group for the two example networks and uses a shared edge scale. It calculates rank-biserial effects as 2 × AUROC − 1, with malignancy positive. The historical montage in Supplementary Figure S1 lacks a complete source-image mapping and is outside the regeneration workflow. Supplementary Figure S4 requires the actual Step 19 image files and cannot be regenerated from numerical tables alone.

The original Figure 8 subsampling draws were unavailable. Step 21 uses a documented reconstruction with NumPy default_rng seed 42 and ten draws. Within each fold and draw, it permutes benign training indices, retains nested subsets of 25%, 50% and 75% (rounded down), and keeps the full training standardization. It refits all 45 references and averages the ten held-out scores per patient before computing each draw's statistics. The full reference uses the Step 03 scores. At 25% retention, reconstructed mean Spearman correlation is 0.998539, mean AUROC 0.938213 and mean rank-biserial correlation 0.876426. The last value differs slightly from the historical approximation of 0.877.

## Numerical checks

| Analysis | Expected result |
|---|---|
| WDBC | AUROC 0.940674, sensitivity 0.844340, specificity 0.919048 |
| WDBC random forests | Mean fold AUROC 0.983736 for original features and 0.981008 for original plus all five summaries |
| FNAC | AUROC 0.691829 in 168 C2 and 88 C5 patients |
| BreaKHis | AUROC 0.548977 in 24 benign and 57 malignant case codes |

The checks cover WDBC computations and the FNAC and BreaKHis analyses from feature tables. Image decoding, segmentation accuracy and cross-hardware reproducibility require separate evaluation.
