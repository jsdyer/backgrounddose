# Background Dose

[Compare Canadian radiation monitoring stations](https://coolcode.ca/backgrounddose/). Choose two Health Canada stations, a year and a measurement. The default compares Halifax’s West St. station with Dartmouth. Permanent results also cover Vancouver Island and two territorial capitals.

<!-- coolcode:guide -->
The Halifax and Dartmouth example opens with published monthly gamma measurements already on screen. Choose any two stations to compare the same calendar months, or select argon-41, xenon-133 or xenon-135. Each bar uses the same scale as its partner. Short months have fewer days to accumulate dose. Below-detection readings and equipment gaps retain their source meanings. The tool compares outdoor station observations and cannot estimate anyone’s personal dose.
Guess which food had more potassium-40 activity. In Halifax in 2015 plain chips measured 439.5 Bq/kg and bananas 163.8 Bq/kg. Try another city or select two other foods.
<!-- /coolcode:guide -->

## Inspect a month

Press **Compare readings** to apply the station pair, year and measurement. Select a month on the chart to read the two station values, highlight the matching table row and include that month in the URL. The optional `month` parameter runs from 1 to 12. **Table row** jumps to the values and the year’s CSV link opens Health Canada’s file. Match the system, station, month and measurement column.

Both bars start at zero and share the largest numeric reading for that year, pair and measurement. A dot marks a nonnumeric entry. Select it to see the source status. **Largest gap** shows the greatest absolute difference among paired numeric readings, using the later month for ties. **Latest pair** returns to the last month with two numbers. If none qualify, both shortcuts are disabled and the chart opens at the latest month with a value or status, or January for an empty year.

## Source and interpretation

Health Canada publishes the [Fixed Point Surveillance monthly dose CSVs and dictionary](https://open.canada.ca/data/en/dataset/f7d4c308-83e0-4e07-8f55-64a005c146cc) under the [Open Government Licence – Canada](https://open.canada.ca/en/open-government-licence-canada). This edition begins in January 2025, when the consolidated English CSVs begin. [Earlier annual tables](https://www.canada.ca/en/health-canada/services/health-risks-safety/radiation/understanding/measurements.html) are available from Health Canada. This tool displays published monthly totals in nanograys per calendar month.

Total air KERMA describes energy transferred by external gamma radiation in air, including natural background radiation. A month can contain a total air KERMA reading even when an individual gas remains below detection. The published monthly detection limits are 6 nGy for argon-41 and 3 nGy for each xenon isotope. A source dash means below detection and x means uncollected. A blank field or missing row has no published value. Comparisons use only paired numeric readings. For indoor radon survey data, visit [Radon Regions](https://coolcode.ca/radonregions/).

The annual files contain both station names and system names. The collector deduplicates identical rows and stops on conflicts. The 2025 file repeats Dartmouth's October–December rows verbatim. We reconcile three spelling variants within the same system (Petewawa/Petawawa, D3 Energy Drive E/D3 Energy Drive and D4 Crago Rd./D4 Crago Rd). Results retain source system labels. The publication date of a file, the measurement month and the date on which CoolCode checked the files have different meanings. Only the check time is used for the freshness probe.

The browser requests the site’s bundled public data file. Selections stay in the tab and the shareable URL. The tool has no accounts, uploads, geolocation requests or saved station preferences.

## Expand or customize

1. Edit the comparisons in `web/config.json` using station keys from `web/data/catalogue.json`. Each preset has a descriptive slug, title, two station keys and an observation year. The first comparison supplies the default. The selectors include all stations in the snapshot.
2. Run `python3 scripts/refresh.py` with network access. It checks the English CSV resources from the configured federal package, validates units, values, coverage and licence, and preserves previous annual editions if their resources rotate out of the catalogue. Review changed station aliases or source columns before updating the parser. No API key is needed. The catalogue stores source URLs and SHA-256 digests by observation year. The separate status file records the last successful check.
3. Run `node --test tests/*.test.mjs`, `python3 -m unittest discover -s tests -v` and `python3 scripts/build.py`. The default build works offline. Preview with `python3 -m http.server --directory dist`. Install `tests/browser-requirements.txt` and Chromium, then run `python3 tests/browser_smoke.py` to check desktop and phone. Set `CHROMIUM_PATH` to use an existing Chromium installation.
4. Push to main. The Pages workflow verifies and publishes the build. The weekly `refresh.yml` workflow accepts manual dispatch and requests a fresh Pages build after a successful data commit. The schedule guard keeps the allowlisted collector enabled. The [station comparison directory](https://coolcode.ca/backgrounddose/results/) and [canonical sitemap](https://coolcode.ca/backgrounddose/sitemap.xml) include every configured example.

## [Total Diet Study · Potassium-40 · 2013–2020](https://coolcode.ca/backgrounddose/#food)

This food quiz uses Health Canada’s Total Diet Study under the [Open Government Licence – Canada](https://open.canada.ca/en/open-government-licence-canada). It is independent of the station chart and its weekly check. Each result applies to a composite sample. Activity cannot establish personal dose or food safety.

From 18,698 published records the script takes all 1,274 as-consumed Potassium-40 results in Bq/Kg. Filter the CSV by sample code or use the record number counting the header as 1. Group by city and study prefix before matching food codes. The quiz requires two distinct codes in one city and round. All results stay in the download, including rounds with only one code. The score uses the full numeric value only when both operators are =. Values tagged <LOD/MDL stay missing. See the [data dictionary](https://open.canada.ca/data/dataset/062c769f-57d7-432e-9d33-1e333a87d6d0/resource/9919a1ab-8090-43c5-ace0-f7f2b209b75c/download/data-dictionary-dictionnaire-donnees-en.txt).

Original [publisher record](https://open.canada.ca/data/en/dataset/062c769f-57d7-432e-9d33-1e333a87d6d0) and [download](https://open.canada.ca/data/dataset/062c769f-57d7-432e-9d33-1e333a87d6d0/resource/2066f835-1750-46a0-b151-5fed6845de60/download/total-diet-study-radionuclides-results-2000-2020.csv). This is a separate, reviewed edition, with no change to the primary tool's refresh cadence. Selections stay in this tab unless you share the generated link.

### Expand or customize the food view

Run `python3 scripts/food.py` or pass a saved download as the first argument. For a new edition, review the fields, coverage, publication terms, and methodology. Pin a newly reviewed SHA-256, captured date and expected row count in `scripts/food.json` and adjust its defaults if desired. Rerun the importer and keep prior files. Update the dated URL in `web/food.mjs`, the linked HTML and guide, then check the anchors in `tests/test_food.py`. Use the normal test, build, browser and main-branch Pages steps before resyncing the CoolCode guide and manifest.
