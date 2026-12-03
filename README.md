# States

A collection of pages, scripts, and data files for exploring U.S. states, counties, and federal grants and spending.

The browser pages use assets in `js_code` and `js_data`. Python utilities and their supporting data are in `python_py`. County-related files are in `countiestsv`.

The grant pages load current opportunities, forecasts, and closed opportunity history from `js_data/`. `python_py/open_grants.py` and `python_py/closed_grants.py` share `python_py/grants_extract.py`, which selects the newest `GrantsDBExtract*.zip` in `grants_xml/` and streams its XML directly; no manual extraction or fixed date-based filename is needed. The scripts save website JavaScript outputs directly to `js_data/` and retain CSV review files in `python_py/data_results/`.

## Assistance Listings refresh

The refreshed website catalog is built from the normalized `assistance_listings/AssistanceListings_DataGov_PUBLIC_CURRENT.csv`, the maintained `objectives.csv` and `eligibility.csv`, the hierarchy CSVs in `assistance_listings/`, and 2014+ state spending data. The current catalog keeps the union of legacy and current program/agency pairs when a program appears in spending data, normalizes the 12 agreed agency-name variants, and retains distinct names for agency reorganizations. The updated dropdowns contain 2,524 program/agency associations across 2,458 program codes. The 388 spending codes absent from both listing versions are excluded.

The updated website data is in `js_data/`; `statesdata.csv` and `countiestsv/countiesdata.csv` are the map data. Existing formula records remain in `js_data/formula.js`; new programs without those structured records are in `js_data/formula_narrative.js`. The Access database file is a separate legacy copy and was not updated; the refreshed CSV tables are the inputs for the website pipeline. Pre-refresh files are backed up under `assistance_refresh_staging/rollback_2026-12-03/`.

The agency dropdown displays `AmeriCorps` under the preserved `CNCS` key and `Veterans Administration` under `VA`. The direct VA subagency label is also standardized to `Veterans Administration`; its program links remain on the same subagency key. Some Defense program titles and descriptions use “Department of War,” while the source agency fields still identify those programs as `DEPT OF DEFENSE` under `DOD`.

`python_py/cfda_description.py` and `python_py/cfda_eligibility.py` export the maintained CSV objects to `python_py/data_results/` without rebuilding or overwriting their curated source CSVs. Review generated files before promoting them to `js_data/`.

`python_py/cfda_spend.py` and `python_py/program_select.py` are deprecated. They belong to the earlier dropdown workflow, which relied on `cfda_spend.csv`; the current website catalog and dropdowns were built by the 2026 Assistance Listings refresh instead. Do not run these scripts as part of the current refresh workflow.

## State map data refresh

`spending.html` reads state-level map data from the root-level `statesdata.csv`. The state spending generator writes raw data to `python_py/data_results/cfda_by_state_spend.csv`, and `python_py/parent_sub_hierarchy.py` transforms it into `python_py/data_results/cfda_by_state_spend_merge.csv`. After both steps finish successfully, review the merged file and then promote it to `statesdata.csv`. A dedicated script should be added to perform this promotion only when all prerequisite files are ready.

## Annual spending data refresh

`spending.html` reads the national annual chart data from the root-level `bar.csv`. The USAspending generator writes a candidate file to `python_py/data_results/cfda_spend_year.csv`. After the generator and all required data preparation steps finish successfully, review the candidate and then promote it to `bar.csv`. A dedicated script should be added to perform this promotion only when the prerequisites are complete and the output is ready to publish.

## County recipient directory

`python_py/cfda_by_county_recipients.py` collects USAspending recipients for program/county combinations present in `python_py/data_results/cfda_by_county_spend.csv`, then fetches one recipient profile per distinct non-null recipient ID. It writes a reviewable CSV to `python_py/data_results/cfda_by_county_recipients.csv`. Search pages and profiles are checkpointed in `python_py/data_results/.cfda_by_county_recipients_checkpoint/`; rerun the script after an interruption to resume. This uses the recipient's current profile address as a contact-location clue, not as place-of-performance evidence. Rows without recipient IDs are retained without profile addresses. Census batch geocoding is a separate later step.

Future work: explore a refresh cycle for the county recipient dataset, including how USAspending's source-specific reporting schedules and nightly data updates could affect a long-running collection or refresh.

## Assistance Listing formula details

`python_py/cfda_formula.py` preserves the existing structured records in `python_py/data_results/formula.js` and writes plain-text formula details for spend-backed codes without a legacy record to `python_py/data_results/formula_narrative.js`. After reviewing a refresh, promote the narrative file to `js_data/`; the legacy `formula.js` remains unchanged unless its structured source is deliberately revised. The spending and county pages load both assets: existing records continue through the structured JSON renderer, and only new codes use the narrative text renderer.
