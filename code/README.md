# How the data was made

These are the Python scripts and Aspen Plus V15 input files behind the website's numbers. The flow is the same for every technique:

1. Python writes Aspen input files (`.inp`) that hold many cases each, plus an index of the cases.
2. Aspen Plus runs them and writes report files (`.rep`).
3. Python reads the reports, adds equipment sizes and costs, and writes the JSON files in [`../data`](../data) that the website loads.

## What is not here

The raw Aspen reports, the result tables, the Excel workbook and the Aspen screenshots are not in this repository. The scripts in steps 1 to 3 that read reports need you to run the input files in your own licensed copy of Aspen Plus first.

## Setup

Python 3 with the packages in `requirements.txt`:

    pip install -r requirements.txt

Run each script from the folder it is in. The step 1 `make_aspen_*.py` scripts take the output folder as an argument, for example `python make_aspen_inputs.py ../aspen` or `python make_aspen_design.py final ../aspen/design`. `make_workbook.py` takes the output file name.

## step1-binary-distillation

Six binary mixtures, over a range of pressures, feed conditions, stage counts and reflux ratios.

| Script in `model/` | What it does |
| --- | --- |
| `column.py`, `study.py` | A separate stage-by-stage column model in Python. It sets starting points for the Aspen cases, supplies physical properties for sizing, and cross-checks the results. Run `study.py` first: it writes `data/`. |
| `prices.py` | Steam, cooling, power and equipment price basis, with sources. |
| `make_aspen_inputs.py`, `make_aspen_rmin.py`, `make_aspen_vle.py` | Write the first Aspen inputs: matching cases, minimum reflux, and equilibrium data. |
| `make_aspen_design.py` | Writes the later rounds, each based on the reports before it: `grid`, then `final`, then the reruns `fix` and `low`. `replaced` picks the reruns that stand in for failed cases. |
| `make_aspen_gui.py`, `aspen_params.py` | Write single-column files for viewing in the Aspen window. |
| `parse_aspen.py`, `aspen_economics.py`, `collect_aspen.py` | Read the reports and build the result tables with sizes and costs. |
| `reprice.py` | Updates the tables after a price change, without rerunning columns. |
| `make_workbook.py`, `overview_figures.py` | Build the Excel workbook and the overview figures. |

The Aspen inputs and case indexes are in `aspen/`, with the later rounds in `aspen/design/`.

`make_aspen_design.py grid` uses the lowest reflux found so far, so running it again after the grid reports exist gives slightly different starting guesses from the files here.

## step2-website-data

- `build_data.py` turns the distillation reports and tables into one JSON file per mixture, plus the equilibrium curves.
- `build_feed.py` adds feed properties for the 3D view.

## step3-more-separations

Absorption, steam stripping, liquid-liquid extraction, and two- and three-phase flash.

- `model/make_inputs.py` and `model/make_lle.py` write the Aspen inputs and `aspen/cases.json`.
- `model/rep.py` reads Aspen reports.
- `model/build_data.py` adds sizes and costs, and writes the website's JSON files. It uses the prices from step 1.

## Running Aspen

`aspen/run_all.ps1` runs every `.inp` file beside it with the Aspen Plus V15 engine and leaves the reports in the same folder. Check the engine path at the top of the script. Then move the `.rep` files to `aspen/reports/`, where the Python scripts look for them. For the files in `aspen/design/`, put a copy of the script in that folder.
