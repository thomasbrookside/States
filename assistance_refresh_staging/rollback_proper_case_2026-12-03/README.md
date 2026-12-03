# States

A collection of pages, scripts, and data files for exploring U.S. states, counties, and federal grants and spending.

The browser pages use assets in `js_code` and `js_data`. Python utilities and their supporting data are in `python_py`. County-related files are in `countiestsv`.

The grant pages use the generated `js_data/current_grants.js` and `js_data/closed_grants.js` files. The existing grant-generation scripts are historical and currently expect a local Grants.gov XML file; they have been left unchanged.

## Assistance Listings refresh

The refreshed website catalog is built from the normalized `assistance_listings/AssistanceListings_DataGov_PUBLIC_CURRENT.csv`, the maintained `objectives.csv` and `eligibility.csv`, the hierarchy CSVs in `assistance_listings/`, and 2014+ state spending data. The current catalog keeps the union of legacy and current program/agency pairs when a program appears in spending data, normalizes the 12 agreed agency-name variants, and retains distinct names for agency reorganizations. The updated dropdowns contain 2,524 program/agency associations across 2,458 program codes. The 388 spending codes absent from both listing versions are excluded.

The updated website data is in `js_data/`; `statesdata.csv` and `countiestsv/countiesdata.csv` are the map data. Existing formula records remain in `js_data/formula.js`; new programs without those structured records are in `js_data/formula_narrative.js`. The Access database file is a separate legacy copy and was not updated; the refreshed CSV tables are the inputs for the website pipeline. Pre-refresh files are backed up under `assistance_refresh_staging/rollback_2026-12-03/`.

The agency dropdown displays `AmeriCorps` under the preserved `CNCS` key and `Veterans Administration` under `VA`. The direct VA subagency label is also standardized to `Veterans Administration`; its program links remain on the same subagency key. Some Defense program titles and descriptions use “Department of War,” while the source agency fields still identify those programs as `DEPT OF DEFENSE` under `DOD`.

`python_py/cfda_description.py` and `python_py/cfda_eligibility.py` export the maintained CSV objects to `python_py/data_results/` without rebuilding or overwriting their curated source CSVs. Review generated files before promoting them to `js_data/`.

## State map data refresh

`spending.html` reads state-level map data from the root-level `statesdata.csv`. The state spending generator writes raw data to `python_py/data_results/cfda_by_state_spend.csv`, and `python_py/parent_sub_hierarchy.py` transforms it into `python_py/data_results/cfda_by_state_spend_merge.csv`. After both steps finish successfully, review the merged file and then promote it to `statesdata.csv`. A dedicated script should be added to perform this promotion only when all prerequisite files are ready.

## Annual spending data refresh

`spending.html` reads the national annual chart data from the root-level `bar.csv`. The USAspending generator writes a candidate file to `python_py/data_results/cfda_spend_year.csv`. After the generator and all required data preparation steps finish successfully, review the candidate and then promote it to `bar.csv`. A dedicated script should be added to perform this promotion only when the prerequisites are complete and the output is ready to publish.

## Assistance Listing formula details

`python_py/cfda_formula.py` preserves the existing structured records in `python_py/data_results/formula.js` and writes plain-text formula details for spend-backed codes without a legacy record to `python_py/data_results/formula_narrative.js`. After reviewing a refresh, promote the narrative file to `js_data/`; the legacy `formula.js` remains unchanged unless its structured source is deliberately revised. The spending and county pages load both assets: existing records continue through the structured JSON renderer, and only new codes use the narrative text renderer.
