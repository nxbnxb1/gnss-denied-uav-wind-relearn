# Fly out, re-learn the wind, then fly into the GNSS-denied zone

A simulation study for a quadrotor. This is an **extension** placed on top of a standard filter (PX4 EKF2 style), not a new filter.

## Idea

1. The UAV flies its normal mission. The extension is off and collects no data.
2. The UAV flies into the GNSS-denied zone.
3. The UAV flies back out to the zone with GNSS.
4. In the GNSS zone, the UAV flies a predefined pattern to estimate the wind, the drag coefficient and the accelerometer offset. The small AI module is switched on at this step; it reads raw sensor data only.
5. The UAV flies straight into the GNSS-denied zone; the AI module keeps reporting the wind to the filter. The metric is the distance flown before the position error exceeds half the corridor width.

## Research questions

- Does flying out to estimate and then flying in go farther than flying straight in?
- Which pattern, which speed, and for how long? Answered with an experiment grid.
- What does the small AI module add over the baseline filter and over a least-squares estimate?
- If the sensors are nearly ideal (errors below 1 %), how much error remains?
- How does it compare with published methods?

## Repository contents

| Path | Contents |
|---|---|
| [docs/DESIGN.md](docs/DESIGN.md) | Study design: procedure, grid, baselines, AI module, metrics |
| [docs/LITERATURE.md](docs/LITERATURE.md) | Papers read in full and what was taken from them |
| [docs/CONFIG_CHECK.md](docs/CONFIG_CHECK.md) | Results of the UAV configuration check and open points |
| [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) | Architecture: baseline filter + AI module that reads raw sensor data (v2); [v1](docs/ARCHITECTURE_v1.md) is superseded |
| [docs/GRID_PLAN.md](docs/GRID_PLAN.md) | Plan for the small (trial) grid and the final grid, causal principles |
| [docs/results/](docs/results/) | Reports of grid runs, with a reading of each result |
| [docs/SIM.md](docs/SIM.md) | Flight simulation: dynamics, controller, test-flight results |
| [sim/](sim/) | Simulator: vehicle and controller (`quad.py`), wind (`wind.py`), sensors and navigation filter (`nav.py`), observer (`observer.py`), AI module (`ai.py`), one full flight (`flight.py`) |
| [scripts/run_grid.py](scripts/run_grid.py), [scripts/merge_grid.py](scripts/merge_grid.py) | Run one shard of an experiment grid; merge shards into a report with paired statistics |
| [scripts/gen_train.py](scripts/gen_train.py), [scripts/train_ai.py](scripts/train_ai.py) | Generate Dryden training flights; train the AI module |
| [.github/workflows/](.github/workflows/) | `wind-data` (download measured wind into the Actions cache), `grid-small` (trial grid on 20 parallel shards) |
| [config/uav.toml](config/uav.toml) | UAV and sensor configuration, each value with its source |
| [scripts/check_config.py](scripts/check_config.py) | Consistency check of the configuration |
| [refs/README.md](refs/README.md) | Reference list and reading status |

## Principles

- Cite only papers that were read in full and are actually relevant.
- Every configuration value must have a source, or be clearly marked as a design choice.
- AI training must never see real wind; it uses Dryden wind only.
- Select the configuration on a development seed set, report on a separate test set.
- Every result number in this repository must be produced by code in this repository.

## Status

The full pipeline exists in simulation: vehicle, controller, sensors, navigation filter, observer, AI module, blind flight, and the trial grid workflow. Results so far come only from the trial grid and are preliminary: the first two trial runs showed no gain from the pattern or the AI module, but the second one traced this to a limit of the reduced navigation filter used then (see [docs/results/](docs/results/)); the filter has since been replaced by an error-state GNSS/INS filter and the runs are being repeated. No claim in this repository has been verified outside simulation.

## Run

```bash
pip install numpy torch
python scripts/run_grid.py --smoke          # quick self-test of the pipeline
```

The grids themselves run on GitHub Actions (`grid-small` workflow); see [docs/GRID_PLAN.md](docs/GRID_PLAN.md).

## Run the configuration check

```bash
python3 scripts/check_config.py
```

Requires Python 3.11 or later, no external libraries.
