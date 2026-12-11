# Data and code for: Borrowed parameters, different answers: how literature transport-layer data steer SCAPS-1D design of tin perovskite solar cells

Authors: Khairul Islam Atol, Jahid Rehman, Department of Electronics and Communication Engineering, Hajee Mohammad Danesh Science and Technology University, Dinajpur 5200, Bangladesh

Related article: submitted to Solar Energy Materials and Solar Cells (citation to be added on acceptance).

This record contains everything needed to check or repeat the study: the transport-layer parameter database with its sources and evidence tiers, the device calibration, the SCAPS-1D batch-simulation scripts, all raw simulation results, the analysis scripts and the figures.

## Contents

| Folder | What it holds |
|---|---|
| `database/` | `tl_sets.json`: the 34 transport-layer parameter sets (C60, PCBM, ICBA, PEDOT:PSS, NiO, PTAA, CuSCN). Every set lists Eg, χ, εr, NC, NV, μn, μp, ND, NA and Nt, the source paper, the evidence tier (A–D) with its justification, other papers that reprint the same values, and verification notes. `tl_sets.csv` is the same table in flat form. |
| `calibration/` | Scripts that build SCAPS-1D device files and calibrate the FASnI3, CsSnI3 and MASnI3 devices (`build_device.py`, `cal_run.py`, `cal_setup.py`, `calib_devices.py`), the calibrated absorber parameters (`calibrated_absorbers.json`), the calibration rounds (`rounds.json`) and the calibration runs (`results/`). |
| `simulation/` | `main_run.py` (all simulation stages of the paper) and `main_config.json` (reference sets, thickness grid, defaults and stage switches). |
| `results/` | Raw results of every stage as CSV (one row per simulated device: Voc, Jsc, FF, PCE, convergence flag, run time), and `bands/` with the SCAPS energy-band output (.eb) of the 17 band-diagram devices. |
| `scaps_example_files/` | SCAPS-1D definition files (.scaps) and J–V output (.iv) written by the scripts, as examples of the device files used. |
| `analysis/` | Python scripts that compute every number and figure in the paper from `results/` (see below). |
| `figures/` | Figures 1–6 of the paper (PDF). |

### Result files and paper sections

| File(s) in `results/` | Paper section |
|---|---|
| `stageA_thickness.csv`, `stageA_best.json` | thickness grid, Section 2.2 |
| `stageB_factorial.csv`, `stageB_retry_wf005.csv`, `stageB_repeat.csv` | 855 baseline devices, Sections 2.4 and 3.2 |
| `stageD_contacts_wf.csv`, `stageE_thick_40_30.csv`, `stageF_absorber_alt.csv`, `stageG_ND_*.csv`, `stageI_NifHTL_*.csv`, `R1b_*`, `R2_*`–`R7_*` | uncertainty budget, Sections 2.5 and 3.3 |
| `stageC_ND.csv` | every fullerene set at fixed ND, and the ICBA band gap, Section 3.3 |
| `nd_test.csv` | Voc of the device of experiment 1 versus fullerene ND, Section 3.5 and Fig. 5b |
| `stageK_morris.csv` | Morris screening, Sections 2.6 and 3.4 |
| `jiang_check.csv`, `jiang_ND_contacts.csv`, `stageJ_nplus.csv`, `stageJ2_nplus_interface.csv` | experiment 1, Sections 2.7.2 and 3.5–3.6 |
| `V_kamarudin.csv` | experiment 2, Sections 2.7.3 and 3.5 |
| `P_physical_model.csv` | conductivity-consistent fullerene model, Sections 2.7.4 and 3.6 |
| `P2_absorber_chi.csv` | absorber electron affinity test, Sections 2.7.5 and 3.6 |
| `bands/*.eb` | band diagrams, Section 2.7.6 and Fig. 6 |

## How to repeat the analysis

Requirements: Python 3.10 or newer with numpy, pandas, scipy and matplotlib. The figure script uses the Times New Roman font if it is installed.

```
cd analysis
python qc.py            # failures, repeatability, quality control (Section 2.8)
python provenance.py    # database statistics and copy chains (Section 3.1)
python ranking.py       # scenario enumeration, Kendall tau, co-best fractions (Section 3.2)
python ranking2.py      # tie-aware metrics and leave-one-paper-out (Section 3.2)
python budget.py        # decision-level uncertainty budget (Section 3.3, Fig. 3)
python morris_final.py  # Morris screening with bootstrap intervals (Section 3.4, Fig. 4)
python validation.py    # checks against the two experiments (Section 3.5)
python figs_ms.py       # Figures 1-6, written to figures_rebuilt/
```

## How to repeat the simulations

The simulations need SCAPS-1D 3.3.11, which is not included here. SCAPS-1D is distributed free of charge by its developers at the University of Gent (https://scaps.elis.ugent.be/). Set the SCAPS folder and the output folder at the top of `simulation/main_run.py` and `calibration/build_device.py` (they point to `D:\Scaps3311` in the original runs), switch on the wanted stage in `main_config.json` and run `python main_run.py`. Each stage appends to its CSV file and skips devices that are already done.

## Licence

Data (database, results, figures): Creative Commons Attribution 4.0 International (CC BY 4.0), see `LICENSE-DATA.md`. Code: MIT licence, see `LICENSE`. Please cite the article and this record when you use them.
