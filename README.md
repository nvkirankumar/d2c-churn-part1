# Part 1 — EDA Audit

This folder contains the Part 1 deliverables for the D2C churn project.

## What is included

- `eda_audit.ipynb` — exploratory notebook with EDA, data quality audit, and churn-risk hypotheses
- `business_memo.md` — short business recommendation memo
- `data_quality_report.md` — data quality findings and remediation notes
- `charts/` — generated chart images
- `execute_notebook.py` — executable notebook runner
- `generate_eda.py` — script to regenerate charts, markdown, and notebook outputs

## Requirements

Install dependencies:

```bash
pip install -r part1/requirements.txt
```

## How to run

From the project root:

```bash
python part1/execute_notebook.py
```

This will execute `part1/eda_audit.ipynb` in-place and embed outputs, including charts.

Alternatively, regenerate the part artifacts manually:

```bash
python part1/generate_eda.py
```

## Notes

- The notebook and scripts first look for local `part1/data/` and fall back to the repo root `data/` folder.
- A local copy of the required Part 1 datasets is included in `part1/data/` for standalone execution.
- Outputs are saved into `part1/charts/` and the notebook is saved in place.
- Use the notebook to inspect analysis and export results as needed.
