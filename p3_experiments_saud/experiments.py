"""
Runs the P2 verification and the P3 experiments, then writes tables and figures to results/.

    python experiments.py              # 30 replications x 60 min for every c and variant
    python experiments.py --reps 20    # minimum required by the brief

Author: Saud Alshdayyid (202304096)
Part:   P3 - experiments, graphs and results analysis.
AI assistance (Claude) was used to draft this code, as permitted by the instructor.
"""
import argparse
import os
import statistics as st
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.normpath(os.path.join(HERE, "..", "p2_simulation_muteb")))   # Muteb's simulation model

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

from simulation import (LAMBDA, MU, SIM_TIME, WAIT_TARGET, FLASH_START, FLASH_END,
                        run_replication, mmc_analytic)

OUT = os.path.join(HERE, "results")
C_VALUES = [3, 4, 5, 6, 7]
VARIANTS = ["base", "B", "A", "C"]
T_975 = {20: 2.093, 30: 2.045}   # t-quantiles for 95% CI (df = n-1)


def ci95(xs):
    n = len(xs)
    t = T_975.get(n, 1.96)
    return t * st.stdev(xs) / n ** 0.5


def run_all(reps):
    rows, traces = [], {}
    for variant in VARIANTS:
        for c in C_VALUES:
            for r in range(reps):
                res = run_replication(c, variant, seed=1000 * c + r)
                if r == 0:
                    traces[(variant, c)] = res["q_trace"]
                res.pop("q_trace")
                rows.append(res)
    return pd.DataFrame(rows), traces


def summarise(df):
    out = []
    for (variant, c), g in df.groupby(["variant", "c"], sort=False):
        a = mmc_analytic(LAMBDA, MU, c)
        out.append({
            "variant": variant, "c": c, "reps": len(g),
            "rho_theory": round(a["rho"], 3),
            "util_sim": round(g.utilization.mean(), 3),
            "avg_wait_s": round(60 * g.avg_wait_min.mean(), 1),
            "wait_ci95_s": round(60 * ci95(list(g.avg_wait_min)), 1),
            "Wq_theory_s": round(60 * a["Wq"], 1) if a["stable"] else None,
            "avg_queue": round(g.avg_queue.mean(), 2),
            "max_queue_mean": round(g.max_queue.mean(), 1),
            "max_queue_worst": int(g.max_queue.max()),
            "pct_wait_over_30s": round(100 * g.p_wait_over_30s.mean(), 1),
            "meets_30s": bool(60 * g.avg_wait_min.mean() < 30),
        })
    return pd.DataFrame(out)


def plot_queue_traces(traces, variant, fname, title):
    fig, ax = plt.subplots(figsize=(9, 4.2))
    for c in C_VALUES:
        tr = traces[(variant, c)]
        ax.step([t for t, _ in tr], [q for _, q in tr], where="post", label=f"c = {c}", lw=1.2)
    if variant == "B":
        ax.axvspan(FLASH_START, FLASH_END, color="orange", alpha=0.15, label="flash sale (2λ)")
    ax.set(xlabel="Simulated time (minutes)", ylabel="Orders waiting in queue", title=title, xlim=(0, SIM_TIME))
    ax.grid(alpha=0.3)
    ax.legend(ncol=3, fontsize=8)
    fig.tight_layout()
    fig.savefig(os.path.join(OUT, fname), dpi=150)
    plt.close(fig)


def plot_comparison(summary):
    fig, axes = plt.subplots(1, 3, figsize=(13, 4.2))
    width = 0.2
    for i, variant in enumerate(VARIANTS):
        s = summary[summary.variant == variant]
        x = [c + (i - 1.5) * width for c in s.c]
        axes[0].bar(x, s.avg_wait_s, width, yerr=s.wait_ci95_s, capsize=2, label=variant)
        axes[1].bar(x, s.max_queue_mean, width, label=variant)
        axes[2].bar(x, s.util_sim, width, label=variant)
    axes[0].axhline(30, color="red", ls="--", lw=1, label="30 s target")
    axes[0].set_yscale("log")
    axes[0].set(title="Average wait (s, log scale, 95% CI)", xlabel="instances c")
    axes[1].set(title="Maximum queue length (mean of reps)", xlabel="instances c")
    axes[2].plot(C_VALUES, [LAMBDA / (c * MU) for c in C_VALUES], "k^--", label="ρ = λ/(cμ)")
    axes[2].set(title="Utilization", xlabel="instances c", ylim=(0, 1.1))
    for ax in axes:
        ax.set_xticks(C_VALUES)
        ax.grid(alpha=0.3, axis="y")
    axes[0].legend(fontsize=7)
    axes[2].legend(fontsize=7)
    fig.tight_layout()
    fig.savefig(os.path.join(OUT, "comparison_chart.png"), dpi=150)
    plt.close(fig)


def plot_conceptual_model():
    fig, ax = plt.subplots(figsize=(10, 3.6))
    ax.axis("off")
    box = dict(boxstyle="round,pad=0.5", fc="#e8f0fe", ec="#1a5fb4")
    ax.text(0.06, 0.55, "Customers\n(orders)\nPoisson λ=20/min", ha="center", va="center", bbox=box, fontsize=9)
    ax.text(0.33, 0.55, "FIFO queue\n(length Q(t))", ha="center", va="center",
            bbox=dict(boxstyle="square,pad=0.6", fc="#fff4e0", ec="#c46a00"), fontsize=9)
    for k, y in enumerate([0.9, 0.7, 0.5, 0.3]):
        lbl = f"Instance {k+1}" if k < 3 else "Instance c"
        ax.text(0.58, y, f"{lbl}\nExp(μ=6/min)", ha="center", va="center", bbox=box, fontsize=8)
        ax.annotate("", xy=(0.52, y), xytext=(0.39, 0.55), arrowprops=dict(arrowstyle="->"))
        ax.annotate("", xy=(0.78, 0.55), xytext=(0.64, y), arrowprops=dict(arrowstyle="->"))
    ax.text(0.58, 0.12, "⋮", ha="center", fontsize=14)
    ax.annotate("", xy=(0.29, 0.55), xytext=(0.12, 0.55), arrowprops=dict(arrowstyle="->"))
    ax.text(0.86, 0.55, "Order\ncompleted\n(departure)", ha="center", va="center", bbox=box, fontsize=9)
    ax.text(0.5, -0.05, "Variant B: λ(t) = 40/min for 20 ≤ t < 35 min, otherwise 20/min",
            ha="center", fontsize=9, color="#c46a00")
    fig.savefig(os.path.join(OUT, "conceptual_model.png"), dpi=150, bbox_inches="tight")
    plt.close(fig)


def verification_table(df):
    """P2: compare simulated utilization (c=5, base) with rho from P1, plus Erlang-C Wq."""
    rows = []
    for c in [4, 5, 6]:
        g = df[(df.variant == "base") & (df.c == c)]
        a = mmc_analytic(LAMBDA, MU, c)
        rows.append({
            "c": c, "rho_P1": round(a["rho"], 4), "util_sim": round(g.utilization.mean(), 4),
            "util_err_pct": round(100 * abs(g.utilization.mean() - a["rho"]) / a["rho"], 2),
            "Wq_theory_s": round(60 * a["Wq"], 2), "Wq_sim_s": round(60 * g.avg_wait_min.mean(), 2),
            "Lq_theory": round(a["Lq"], 3), "Lq_sim": round(g.avg_queue.mean(), 3),
        })
    return pd.DataFrame(rows)


def long_run_check():
    """Extra verification: 10 long runs (2000 min) at c=5 remove the warm-up bias."""
    us, ws = [], []
    for r in range(10):
        res = run_replication(5, "base", seed=90000 + r, sim_time=2000)
        us.append(res["utilization"])
        ws.append(res["avg_wait_min"])
    return st.mean(us), 60 * st.mean(ws)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--reps", type=int, default=30)
    args = ap.parse_args()
    os.makedirs(OUT, exist_ok=True)

    df, traces = run_all(args.reps)
    df.to_csv(os.path.join(OUT, "all_replications.csv"), index=False)
    summary = summarise(df)
    summary.to_csv(os.path.join(OUT, "summary.csv"), index=False)
    ver = verification_table(df)
    ver.to_csv(os.path.join(OUT, "verification.csv"), index=False)
    lu, lw = long_run_check()

    plot_conceptual_model()
    plot_queue_traces(traces, "base", "queue_length_base.png", "Queue length over time — base model (replication 1)")
    plot_queue_traces(traces, "B", "queue_length_variantB.png", "Queue length over time — Variant B flash sale (replication 1)")
    plot_comparison(summary)

    pd.set_option("display.width", 200)
    print("\n=== P1: utilization ===")
    for c in [3, 4, 5]:
        rho = LAMBDA / (c * MU)
        print(f"c={c}: rho = {rho:.3f}  ->  {'STABLE' if rho < 1 else 'UNSTABLE'}")
    print("\n=== P2: verification (base model) ===")
    print(ver.to_string(index=False))
    print(f"Long-run check c=5 (10 x 2000 min): util = {lu:.4f}, Wq = {lw:.2f} s")
    print(f"\n=== P3: summary ({args.reps} replications x {SIM_TIME:.0f} min) ===")
    print(summary.to_string(index=False))
    print(f"\nFigures and CSV files written to {OUT}")
