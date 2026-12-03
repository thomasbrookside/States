# States

A collection of pages, scripts, and data files for exploring U.S. states, counties, and federal grants and spending.

The browser pages use assets in `js_code` and `js_data`. Python utilities and their supporting data are in `python_py`. County-related files are in `countiestsv`.

The grant pages use the generated `js_data/current_grants.js` and `js_data/closed_grants.js` files. The existing grant-generation scripts are historical and currently expect a local Grants.gov XML file; they have been left unchanged.

## State map data refresh

`spending.html` reads state-level map data from the root-level `statesdata.csv`. The state spending generator writes raw data to `python_py/data_results/cfda_by_state_spend.csv`, and `python_py/parent_sub_hierarchy.py` transforms it into `python_py/data_results/cfda_by_state_spend_merge.csv`. After both steps finish successfully, review the merged file and then promote it to `statesdata.csv`. A dedicated script should be added to perform this promotion only when all prerequisite files are ready.

## Annual spending data refresh

`spending.html` reads the national annual chart data from the root-level `bar.csv`. The USAspending generator writes a candidate file to `python_py/data_results/cfda_spend_year.csv`. After the generator and all required data preparation steps finish successfully, review the candidate and then promote it to `bar.csv`. A dedicated script should be added to perform this promotion only when the prerequisites are complete and the output is ready to publish.

## Assistance Listing formula details

`python_py/cfda_formula.py` preserves the existing structured records in `python_py/data_results/formula.js` and writes plain-text formula details for spend-backed codes without a legacy record to `python_py/data_results/formula_narrative.js`. After reviewing a refresh, promote both files to `js_data/`. The spending and county pages load both assets: existing records continue through the structured JSON renderer, and only new codes use the narrative text renderer.
