# SENG 363 Group Project — Order Module Simulation (Variant B: Flash Sale)

Discrete-event simulation (Python + SimPy) of an online store's Order Module: an M/M/c queue with
λ = 20 orders/min, μ = 6 orders/min per instance. **Variant B**: the arrival rate doubles to 40 orders/min
for 15 minutes (minutes 20–35). Goal: smallest number of instances `c` with average wait < 30 s.

**Team:** Bshr Alshammari (202304088) · Muteb Alrashdan (202304115) · Saud Alshdayyid (202304096)

## Repository structure (one folder per member)
| Folder | Member | Part |
|---|---|---|
| [`p1_model_report_bshr/`](p1_model_report_bshr) | Bshr Alshammari | P1 conceptual model, ρ values, final report (`report/`) |
| [`p2_simulation_muteb/`](p2_simulation_muteb) | Muteb Alrashdan | P2 DES implementation (`simulation.py`) and verification |
| [`p3_experiments_saud/`](p3_experiments_saud) | Saud Alshdayyid | P3 experiments, tables and graphs (`results/`) |
| `MEETING_LOG.md` | All | Meetings, decisions, peer ratings |

AI assistance (Claude) was used to draft code and text, as permitted by the instructor.

## How to run (from the repository root)
```bash
pip install -r requirements.txt
python p2_simulation_muteb/simulation.py -c 5 --variant B --seed 1   # one replication
python p3_experiments_saud/experiments.py                            # all experiments (--reps 20 for the minimum)
python p1_model_report_bshr/make_report.py                           # rebuild the Word report
```

## Key results (30 replications × 60 min)
| c | ρ (λ=20) | Base: avg wait | Variant B: avg wait | Variant B: max queue (mean) |
|---|---|---|---|---|
| 3 | 1.111 (unstable) | 187 s | 515 s | 436 |
| 4 | 0.833 | 10.6 s | 263 s | 244 |
| 5 | 0.667 | 2.0 s | 105 s | 166 |
| 6 | 0.556 | 0.5 s | 27.3 ± 4.4 s | 74 |
| 7 | 0.476 | 0.2 s | 5.6 ± 2.0 s | 29 |

Verification: with c = 5 the simulated utilization is 0.661 vs ρ = 0.667 (long runs: 0.668).

**Recommendation:** c = 7 during the flash sale (or auto-scale 5 → 7 for the sale window).
