# Real measured wind data

Raw data are not included in the repository. A script downloads from the original source, keeps one anemometer only, and stores compact files in `data/wind/` (this directory is ignored by git).

## Sources

| Set | Source | Licence | Wind | Original size | Status |
|---|---|---|---|---|---|
| MoTUS | D. Mauree, "MoTUS data for 2018", EPFL, Zenodo, doi:10.5281/zenodo.1033386. Mast on the EPFL campus (Lausanne), Gill WindMaster sonic anemometers, 20 Hz | CC BY 4.0 | urban, mostly light | 7.5 GB (62 days, 13 anemometers per day) | fetched by `scripts/get_wind.py`; about 7 MB per day after compression |
| ASIT | "ASIT TKE Experiment: Observations 2019-2020", offshore tower at Martha's Vineyard, Zenodo record 12802958, 20 Hz | CC BY 4.0 | marine, moderate and strong | 5.8 GB (one tar file) | not downloaded |
| WFIP2 | Wind Forecast Improvement Project 2, station met.z21, 20 Hz sonic anemometer at 21 m, Wind Data Hub (a2e.energy.gov) | CC BY 4.0 | complex terrain, all levels | about 100 MB per station-day | needs a Wind Data Hub account; not downloaded |

## Compact file format

`data/wind/motus/<yyyy-mm-dd>.npz`:
- `ned_cms`: int16, n × 3, wind blowing towards north, east, down, in cm/s;
- `sec`: int32, seconds since 00:00 of the day;
- `bad`: number of bad lines dropped; `anem`: anemometer number.

## Open points

- The height of anemometer 7, and whether the anemometer's north axis coincides with true north: Mauree et al. (BSA 2017) must be read before use in a paper. The absolute direction does not affect the experiments, because the inbound heading is set randomly relative to the wind.
- ASIT: according to the data description, the horizontal wind components have been detrended and each 20-minute file has only one mean direction; to be checked when downloading.

## Proposed list (2026-12-06, awaiting approval)

Suitability criteria: freely downloadable without an account; 10 Hz or more; all 3 components; continuous recording over many days; anemometer height near the flight altitude (about 20–50 m); true wind direction preserved; licence allows reuse.

| # | Set | Terrain | Height | Rate | Period | Original size | Checked |
|---|---|---|---|---|---|---|---|
| 1 | MoTUS, Zenodo 1033386 | urban (EPFL, Lausanne) | anemometer 7, not confirmed | 20 Hz | 62 days, 10–12/2018 | 7.5 GB, daily files | 2 days downloaded and converted |
| 2 | Hartheim DE-Har, Zenodo 18709856 (2025; the years 2020–2024 have separate records) | above forest canopy, Rhine plain (Germany) | 27 m according to the metadata in the file (the description says 29 m); canopy 18 m | 20 Hz | whole year | 28.7 GB per year, monthly files of about 2.8 GB | one 30-minute file opened: raw U, V, W, north offset 300° |
| 3 | PIANO EC_Centre, Zenodo 5795431 | rooftop in central Innsbruck (Austria), with foehn wind | 42.8 m | 10 Hz | 9/2017–1/2018, 5607 30-minute files | 2.7 GB | one file opened: Ux, Uy, Uz in anemometer axes; the mounting angle is in the FluxData file |
| 4 | ASIT, Zenodo 12802958 | marine, offshore tower (USA) | about 21 m | 20 Hz | 10/2019–2/2020 | 5.8 GB, one file | not opened; wind direction may have only one value per 20 minutes |

All are CC BY 4.0.

Considered and rejected:
- TEAMx Nafingalm (Zenodo 19609145), high mountain: anemometer at only 5 m.
- PIANO EC_East, EC_South, EC_West: anemometers at about 2.5 m.
- FINO1 2008 (Zenodo 15826899), offshore: one 26.5 GB file, and the data have been rotated into the hourly mean wind direction, so the true direction is lost.
- Mahomet (Zenodo 20045165), maize field: only 7.5 hours.

Backup: Beijing 325 m meteorological tower (Zenodo 19839483), 10 Hz, levels at 15, 47, 80 m, one month; one 14.2 GB file, not opened.

Unknown: the wind-speed distribution of sets 2, 3, 4. Statistics must be computed before defining the wind classes.

## Decision (2026-12-06)

Three sets are used: **MoTUS** (urban), **PIANO EC_Centre** (city roof, foehn) and **Hartheim DE-Har** (above forest). ASIT is dropped. `scripts/get_wind.py` draws 10 random days per set with a fixed seed. Download status and wind statistics are in the summary of the latest `wind-data` workflow run. Samples with any component above 40 m/s are treated as spikes and removed when the data are read.

## Wind cases of the final grid (2026-12-10)

The final grid flies 15 fixed segments, 5 per set, listed in `config/wind_cases.json`. They were chosen by
`scripts/select_wind.py` from the wind alone (mean speed, gustiness, slow drift), so that the five of a set differ
as much as possible; the table is in `docs/results/wind_cases_2026-12-10.md`. The earlier split into development and
test days is no longer used: every day had already been flown in diagnostic runs, so no measured wind is unseen.
The AI module is trained on Dryden wind only and never sees measured wind.
