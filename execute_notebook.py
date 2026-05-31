"""
execute_notebook.py
-------------------
Executes part1/eda_audit.ipynb end-to-end using nbconvert's ExecutePreprocessor
and saves the outputs (including chart images) back in-place.

Run from the PROJECT ROOT:
    python part1/execute_notebook.py

  OR use nbconvert directly:
    python -m jupyter nbconvert --to notebook --execute --inplace \\
        part1/eda_audit.ipynb \\
        --ExecutePreprocessor.timeout=300 \\
        --ExecutePreprocessor.kernel_name=python3

Note: matplotlib.use("Agg") has been removed from the notebook source.
The IPython kernel used by nbconvert automatically activates the inline
backend, which captures plt.show() calls as image/png display outputs.

The cwd is set to the project root so that data/customers.csv paths resolve.
"""

import os
import sys
import nbformat
from nbconvert.preprocessors import ExecutePreprocessor

# ── Paths ──────────────────────────────────────────────────────────────────────
SCRIPT_DIR   = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = SCRIPT_DIR
NOTEBOOK_PATH = os.path.join(SCRIPT_DIR, "eda_audit.ipynb")

print(f"Project root  : {PROJECT_ROOT}")
print(f"Notebook path : {NOTEBOOK_PATH}")
print()

# ── Load ───────────────────────────────────────────────────────────────────────
with open(NOTEBOOK_PATH, "r", encoding="utf-8") as f:
    nb = nbformat.read(f, as_version=4)

# ── Execute ────────────────────────────────────────────────────────────────────
ep = ExecutePreprocessor(
    timeout=300,
    kernel_name="python3",
)

print("Executing notebook (timeout=300s) ...")
ep.preprocess(nb, {"metadata": {"path": PROJECT_ROOT}})
print("Execution complete.")

# ── Save in-place ──────────────────────────────────────────────────────────────
with open(NOTEBOOK_PATH, "w", encoding="utf-8") as f:
    nbformat.write(nb, f)
print(f"Saved: {NOTEBOOK_PATH}")

# ── Verify outputs are embedded ────────────────────────────────────────────────
code_cells   = [c for c in nb.cells if c.cell_type == "code"]
cells_with_outputs = sum(1 for c in code_cells if c.get("outputs"))
cells_with_images  = sum(
    1 for c in code_cells
    if any(
        out.get("output_type") in ("display_data", "execute_result")
        and "image/png" in out.get("data", {})
        for out in c.get("outputs", [])
    )
)

print()
print("-- Verification ----------------------------------------------------------")
print(f"  Total code cells        : {len(code_cells)}")
print(f"  Cells with any output   : {cells_with_outputs}")
print(f"  Cells with image/png    : {cells_with_images}")

if cells_with_images == 0:
    print()
    print("WARNING: No image/png outputs found.")
    print("This may indicate plt.show() is not rendering to the notebook.")
    print("The notebook was saved with text outputs only.")
    sys.exit(1)
else:
    print()
    print(f"SUCCESS: {cells_with_images} chart(s) embedded as image/png in the notebook.")
