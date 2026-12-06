# References

PDF files are not included in the repository (publisher copyright). Only the source codes used in `config/uav.toml` and their status are listed here.

## Configuration sources

| Code | Document | Status in this repository |
|---|---|---|
| CB | H. Chen, H. Bai, "Model-Based Invariant Filters for Quadcopter Wind Estimation", IEEE Trans. Aerospace and Electronic Systems 62 (2026) 528–537, doi:10.1109/TAES.2025.3623086 | Not re-read |
| ICM | TDK InvenSense ICM-20689 datasheet, DS-000114 rev 2.2 | Not re-read |
| IST | iSentek IST8310 datasheet v1.5 | Not re-read |
| MS | TE MS5611-01BA03 datasheet 06/2017 | Not re-read |
| UBX | u-blox NEO-M8 data sheet, UBX-15031086 | Not re-read |
| TM | T-Motor MN505-S KV320, test table (store.tmotor.com) | Not re-read |
| MIL | MIL-F-8785C, low-altitude Dryden model | Not re-read |
| PX4 | PX4-Autopilot EKF2 (drag fusion), parameter documentation | Not re-read |

"Not re-read" means the value was copied from secondary notes and has not yet been checked against the original source in this repository.

## Wind data

| Set | Source |
|---|---|
| MoTUS (EPFL), 20 Hz | doi:10.5281/zenodo.1033386, CC BY 4.0 |
| WFIP2, tower met.z21, 20 Hz | https://a2e.energy.gov |

## Scientific literature

List and takeaways: [docs/LITERATURE.md](../docs/LITERATURE.md).

## Comparison methods to read in full before implementing

- Mohamed & Schwarz, J. Geodesy 73 (1999), doi:10.1007/s001900050236 (innovation-based adaptive Kalman).
- Särkkä & Nummenmaa, IEEE TAC 54 (2009), doi:10.1109/TAC.2008.2008348 (variational adaptive Kalman).
