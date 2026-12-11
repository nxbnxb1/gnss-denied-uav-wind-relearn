# Fly out, re-learn the wind, then fly into the GNSS-denied zone

A simulation study for a quadrotor. The navigation filter is a standard one (ArduPilot EKF3 style, the filter of the airframe used: 3DR Solo, 1.5 kg); the study adds a flight procedure and a small AI module that tunes that filter.

## Idea

1. The UAV flies its normal mission and enters a zone without GNSS.
2. After 5 s it acts on the loss: it flies back out to the zone with GNSS.
3. There it flies a pattern (speed changing all the time) so that the filter re-learns the wind and the sensor errors.
4. It returns to the original track, takes a run-up and flies straight into the denied zone.

The measure is the distance flown without GNSS before the position error exceeds half the corridor width.

An "AI filter" can replace the default filter: a small AI module sets the filter's process noise (attitude,
velocity, wind) every 2 s. It does **not** estimate the wind or anything else. It is trained on synthetic (Dryden)
wind only, switched on when the GNSS loss is noticed, and fine-tuned in flight while GNSS is available.

## Groups compared

| Group | Flight | Filter |
|---|---|---|
| A (baseline) | straight on, never turns back | default |
| B | straight on | AI filter |
| C | pattern | default |
| D | pattern | AI filter |
| E (proposal) | pattern, blind flight at the highest speed | AI filter |

The full plan (scenario, patterns, grid, analysis, known limits) is in [docs/PLAN.md](docs/PLAN.md).

## Repository contents

| Path | Contents |
|---|---|
| [docs/PLAN.md](docs/PLAN.md) | The study plan: the single description of what is simulated and compared |
| [config/uav_solo.toml](config/uav_solo.toml) | The airframe (3DR Solo), its sensors and filter settings, every value with its source |
| [config/wind_cases.json](config/wind_cases.json) | The 15 measured wind cases of the final grid; how they were chosen: [docs/results/wind_cases_2026-12-10.md](docs/results/wind_cases_2026-12-10.md) |
| [docs/WIND_DATA.md](docs/WIND_DATA.md) | Measured wind data: sources, licences, format |
| [docs/LITERATURE.md](docs/LITERATURE.md), [refs/README.md](refs/README.md) | Papers read and what was taken from them |
| [sim/](sim/) | Simulator: vehicle and controller (`quad.py`), wind (`wind.py`), sensors and navigation filter (`nav.py`), AI module with the PyTorch copy of the filter (`ai.py`), one full flight (`flight.py`) |
| [scripts/run_grid.py](scripts/run_grid.py), [scripts/merge_grid.py](scripts/merge_grid.py) | Run one shard of the grid; merge the shards into the report |
| [scripts/gen_train.py](scripts/gen_train.py), [scripts/train_ai.py](scripts/train_ai.py), [scripts/make_fig_learning.py](scripts/make_fig_learning.py) | Training flights in Dryden wind; training; learning curve |
| [scripts/check_config.py](scripts/check_config.py), [scripts/check_ai.py](scripts/check_ai.py) | Checks: configuration and pattern geometry; PyTorch filter against the numpy filter |
| [scripts/get_wind.py](scripts/get_wind.py), [scripts/select_wind.py](scripts/select_wind.py), [scripts/wind_stats.py](scripts/wind_stats.py) | Download, choose and describe the measured wind |
| [.github/workflows/](.github/workflows/) | `grid-final` (everything: training, learning curve, grid, report), `smoke` (quick checks), `wind-data`, `select-wind` |
| [_rac/](_rac/) | Old designs, old results and unused code; kept for the record only, not to be used |

## Principles

- Cite only papers that were read in full and are actually relevant.
- Every configuration value must have a source, or be clearly marked as a design choice.
- AI training must never see measured wind; it uses Dryden wind only. Evaluation uses measured wind only.
- The baseline of every comparison is the default filter flying straight on.
- Every result number in this repository must be produced by code in this repository.

## Status

2026-12-11 (later): the extension below was withdrawn. The code is back to the AI module of 2026-12-10 with its
trained parameters (`models/tuner_2026-12-10.pt`); the extended version is at commit a99a724.

2026-12-11: the AI filter was extended (drag-scale estimate, wind step from the AI; docs/PLAN.md section 5) and the whole
grid was flown again (run 48679230509, commit a99a724): 2160 flights on 15 measured wind cases, none failed.
Report: [docs/results/final_grid_2026-12-11.md](docs/results/final_grid_2026-12-11.md), all cells in
[final_grid_2026-12-11_cells.csv](docs/results/final_grid_2026-12-11_cells.csv), learning curve in
[docs/figures/learning_curve_2026-12-11.pdf](docs/figures/learning_curve_2026-12-11.pdf), model `models/tuner_2026-12-11.pt`.

Median difference in blind distance within a flight, W = 100 m, 95 % interval over wind cases:

| Comparison | Difference |
|---|---|
| Pattern + AI filter vs baseline (D vs A) | -3 % [-8, -1] |
| AI filter on the straight-on vehicle (B vs A) | -3 % [-7, -0] |
| Pattern with the default filter (C vs A) | +1 % [-1, +2] |
| Drag-scale estimate alone (no AI), straight / pattern | 0 % / 0 % |
| AI without fine-tuning, on top of the drag-scale estimate, straight / pattern | +1 % [-1, +3] / +1 % [-2, +3] |
| Oracle that is given the true wind, straight on vs baseline | +43 % [+12, +81] |

The extension did not help. Training stopped on the plateau rule after 250 steps with the wind error in blind
flight unchanged (0.81 against 0.83 m/s on the validation flights), and on the measured wind the estimate still does
not follow the wind in blind flight (follow ratio -0.02, report section 6b). On the pattern the drag-scale error
falls from 7.4 % to 2.6 %, without a gain in blind distance. Fine-tuning in flight lowers the median distance of
both AI arms (B 626 m against 704 m without it; D 609 m against 672 m).

The earlier result, when the AI only tuned the filter's noise:

2026-12-10: the final grid was flown (run 48475260179, commit 612c6e9): 2160 flights on 15 measured wind cases, none failed.
Report: [docs/results/final_grid_2026-12-10.md](docs/results/final_grid_2026-12-10.md), all cells in
[final_grid_2026-12-10_cells.csv](docs/results/final_grid_2026-12-10_cells.csv), learning curve in
[docs/figures/learning_curve.pdf](docs/figures/learning_curve.pdf).

Median difference in blind distance within a flight, W = 100 m, 95 % interval over wind cases:

| Comparison | Difference |
|---|---|
| Pattern + AI filter vs baseline (D vs A) | +3 % [+1, +4] |
| AI filter on the straight-on vehicle (B vs A) | +1 % [+0, +3] |
| Pattern with the default filter (C vs A) | +1 % [-1, +2] |
| Fine-tuning in flight | 0 % |
| Oracle that is given the true wind, straight on vs baseline | +43 % [+14, +84] |

The pattern halves the wind error at the boundary, but the blind distance hardly changes; the blind speed is what
moves the distance most (both runs). Everything older is in `_rac/` and must not be used.

## Run

```bash
pip install numpy torch
python scripts/check_config.py              # configuration and pattern geometry
python scripts/run_grid.py --smoke          # one simulated flight, determinism
python scripts/check_ai.py --flight         # PyTorch filter against the numpy filter
```

Training and the grid run on GitHub Actions (workflow `grid-final`).
