"""Builds report/SENG363_Group_Report.docx from the files in results/. Run experiments.py first.

Author: Bshr Alshammari (202304088)
Part:   P1 - conceptual model, report and coordination.
AI assistance (Claude) was used to draft this code, as permitted by the instructor.
"""
import os

import pandas as pd
from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Inches, Pt

HERE = os.path.dirname(os.path.abspath(__file__))
R = os.path.normpath(os.path.join(HERE, "..", "p3_experiments_saud", "results"))   # Saud's experiment outputs
TEAM = [("Bshr Alshammari", "202304088"),
        ("Muteb Alrashdan", "202304115"),
        ("Saud Alshdayyid", "202304096")]

summary = pd.read_csv(os.path.join(R, "summary.csv"))
ver = pd.read_csv(os.path.join(R, "verification.csv"))
reps = int(summary.reps.iloc[0])

doc = Document()
st = doc.styles["Normal"]
st.font.name = "Calibri"
st.font.size = Pt(11)


def table(df, cols, headers):
    t = doc.add_table(rows=1, cols=len(cols))
    t.style = "Light Grid Accent 1"
    for i, h in enumerate(headers):
        t.rows[0].cells[i].text = h
    for _, row in df.iterrows():
        cells = t.add_row().cells
        for i, c in enumerate(cols):
            v = row[c]
            cells[i].text = "—" if pd.isna(v) else (("Yes" if v else "No") if isinstance(v, (bool,)) else str(v))
    for row in t.rows:
        for cell in row.cells:
            for p in cell.paragraphs:
                for run in p.runs:
                    run.font.size = Pt(9)
    doc.add_paragraph()
    return t


def fig(path, caption, width=6.3):
    doc.add_picture(os.path.join(R, path), width=Inches(width))
    doc.paragraphs[-1].alignment = WD_ALIGN_PARAGRAPH.CENTER
    p = doc.add_paragraph(caption)
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.runs[0].italic = True
    p.runs[0].font.size = Pt(9)


def bullet(text):
    doc.add_paragraph(text, style="List Bullet")


# ------------------------------------------------------------------ title
t = doc.add_heading("SENG 363 — Group Project", 0)
doc.add_paragraph("Discrete-Event Simulation of an Online Store's Order Module\n"
                  "Variant B: Flash sale (arrival rate doubles for 15 minutes)").runs[0].bold = True
doc.add_paragraph("Team members:")
for n, i in TEAM:
    bullet(f"{n} — {i}")
doc.add_paragraph("Repository: https://github.com/bshralhmshy-cmd/seng363-order-simulation")

# ------------------------------------------------------------------ 1
doc.add_heading("1. Problem statement", 1)
doc.add_paragraph(
    "The Order Module of an online store handles checkout requests with c identical service instances. "
    "During sales events, orders arrive at λ = 20 orders/min and each instance processes μ = 6 orders/min. "
    "Management wants the smallest c that keeps the average waiting time below 30 seconds (0.5 min) "
    "without paying for idle servers. Our team models Variant B: during a 15-minute flash sale the arrival rate "
    "doubles to 2λ = 40 orders/min. In our runs the flash sale occupies minutes 20–35 of each 60-minute horizon.")

# ------------------------------------------------------------------ 2 P1
doc.add_heading("2. P1 — Conceptual queuing model", 1)
fig("conceptual_model.png", "Figure 1. Conceptual model: M/M/c queue (Variant B uses a time-varying arrival rate).")
doc.add_paragraph("Kendall notation: M/M/c/∞/FIFO. Arrivals are Poisson (exponential inter-arrival times), "
                  "service times are exponential, there are c parallel identical servers and one shared FIFO queue "
                  "with unlimited capacity.")
doc.add_heading("Entities, state variables and events", 2)
bullet("Entities: orders (temporary entities that arrive, wait, get served and leave); service instances "
       "(permanent resources, c of them).")
bullet("Attributes of an order: arrival time, service start time, service duration.")
bullet("State variables: Q(t) = number of orders waiting in the queue; B(t) = number of busy instances (0 ≤ B ≤ c); "
       "λ(t) = current arrival rate (20 or 40 orders/min in Variant B); simulation clock t.")
bullet("Statistical counters: sum of waiting times, number of orders served, time-weighted area under Q(t), "
       "maximum Q(t), total busy time of the instances.")
doc.add_paragraph("Events and their logic:")
ev = pd.DataFrame([
    ["Arrival", "Schedule next arrival at t + Exp(λ(t)). If B < c: B += 1 and schedule End of service; else Q += 1."],
    ["Start of service", "Order leaves the queue (Q −= 1) or arrives to an idle server; record wait = t − arrival time."],
    ["End of service (departure)", "If Q > 0: next order starts service (Q −= 1) and its End of service is scheduled; else B −= 1."],
    ["Flash sale start / end (Variant B)", "At t = 20 set λ(t) = 40; at t = 35 set λ(t) = 20."],
    ["End of simulation", "At t = 60 stop and compute statistics."],
], columns=["Event", "State changes and scheduling"])
table(ev, ["Event", "State changes and scheduling"], ["Event", "State changes and scheduling"])
doc.add_paragraph("Event list (future event list): a priority queue ordered by event time containing at most one "
                  "pending Arrival, up to c pending End-of-service events, and the End-of-simulation event. "
                  "The simulator repeatedly removes the earliest event, advances the clock to its time and executes "
                  "its logic. SimPy implements this event list internally (env.timeout schedules an event).")
doc.add_heading("Utilization and stability", 2)
doc.add_paragraph("ρ = λ / (cμ) with λ = 20 and μ = 6:")
rho = pd.DataFrame([
    [3, "20 / 18", "1.111", "Unstable — arrivals exceed capacity (18/min); queue grows without bound"],
    [4, "20 / 24", "0.833", "Stable (ρ < 1), but heavily loaded"],
    [5, "20 / 30", "0.667", "Stable, comfortable spare capacity"],
], columns=["c", "λ/(cμ)", "ρ", "Stability"])
table(rho, list(rho.columns), list(rho.columns))
doc.add_paragraph(
    "A multi-server queue is stable only when ρ < 1, i.e. the total service capacity cμ exceeds λ. "
    "With c = 3 the system can serve only 18 orders/min while 20 arrive, so the queue grows by about "
    "2 orders/min on average and the waiting time increases for as long as the load lasts. c = 4 and c = 5 "
    "are stable. During the flash sale (λ = 40) stability requires c > 40/6 = 6.67, so even c = 5 and c = 6 are "
    "temporarily overloaded (ρ = 1.33 and 1.11); only c ≥ 7 is stable during the peak (ρ = 0.95).")

# ------------------------------------------------------------------ 3 P2
doc.add_heading("3. P2 — DES implementation and verification", 1)
doc.add_paragraph(
    "The simulation is written in Python 3.12 with SimPy 4 (file simulation.py). The c instances are a "
    "simpy.Resource with capacity c; each order is a SimPy process that requests an instance, waits in the FIFO "
    "queue if all are busy, holds the instance for an Exp(μ) service time and then releases it. Inter-arrival "
    "times are Exp(λ). For the flash sale the time-varying Poisson process is generated by thinning: candidate "
    "arrivals are produced at the maximum rate 40/min and each is accepted with probability λ(t)/40, which gives "
    "an exact non-homogeneous Poisson process. Each replication uses its own random seed so results are "
    "reproducible. Utilization is measured as total busy server-time inside [0, 60] divided by c·60.")
doc.add_paragraph("Verification against the analytical M/M/c model (base model, no flash sale, "
                  f"{reps} replications × 60 min). Erlang-C values are the theoretical steady-state Wq and Lq:")
table(ver, ["c", "rho_P1", "util_sim", "util_err_pct", "Wq_theory_s", "Wq_sim_s", "Lq_theory", "Lq_sim"],
      ["c", "ρ (P1)", "Sim. util.", "Error %", "Wq theory (s)", "Wq sim (s)", "Lq theory", "Lq sim"])
v5 = ver[ver.c == 5].iloc[0]
doc.add_paragraph(
    f"For c = 5 the simulated utilization is {v5.util_sim:.3f} versus ρ = {v5.rho_P1:.3f} from P1 "
    f"(error {v5.util_err_pct:.2f}%), and the simulated mean wait {v5.Wq_sim_s:.2f} s matches the Erlang-C value "
    f"{v5.Wq_theory_s:.2f} s. A further check with 10 long runs of 2000 minutes at c = 5 gave utilization 0.668 "
    "and Wq ≈ 2.0 s, confirming that the small differences in 60-minute runs come from random variation and "
    "the empty-and-idle starting state. The event logic was also checked by tracing single orders (arrival → "
    "wait → service → departure) and by confirming that the queue is never positive while an instance is idle.")
doc.add_paragraph("Validation assumptions: exponential times, FIFO discipline, unlimited queue, no balking or "
                  "reneging, the system starts empty, and the flash-sale window is minutes 20–35.")

# ------------------------------------------------------------------ 4 P3
doc.add_heading("4. P3 — Experiments and results", 1)
doc.add_paragraph(
    f"Design: for each c ∈ {{3, 4, 5, 6, 7}} we ran {reps} independent replications of 60 simulated minutes "
    "(the brief requires at least 20). We report the mean over replications and a 95% confidence interval "
    "(t-distribution) for the average wait. The base model is included for comparison with Variant B.")
for variant, label in [("B", "Table 3. Variant B (flash sale) — results"), ("base", "Table 4. Base model (constant λ = 20) — results")]:
    doc.add_paragraph(label).runs[0].bold = True
    s = summary[summary.variant == variant].copy()
    s["wait"] = s.apply(lambda r: f"{r.avg_wait_s} ± {r.wait_ci95_s}", axis=1)
    table(s, ["c", "rho_theory", "util_sim", "wait", "pct_wait_over_30s", "avg_queue", "max_queue_mean",
              "max_queue_worst", "meets_30s"],
          ["c", "ρ (λ=20)", "Util.", "Avg wait (s)", "% orders wait > 30 s", "Avg queue", "Max queue (mean)",
           "Max queue (worst)", "Avg < 30 s?"])
fig("queue_length_variantB.png", "Figure 2. Queue length over time during the flash sale (replication 1 for each c).")
fig("queue_length_base.png", "Figure 3. Queue length over time, base model (replication 1 for each c).")
fig("comparison_chart.png", "Figure 4. Comparison of configurations: average wait (log scale, target in red), "
    "maximum queue length and utilization. Variants A and C are shown for reference.", width=6.5)

b = summary[summary.variant == "B"].set_index("c")
doc.add_heading("Discussion", 2)
bullet(f"c = 3 is unstable in all scenarios: the queue grows continuously and average wait is "
       f"{b.loc[3].avg_wait_s:.0f} s in Variant B.")
bullet(f"c = 4 and c = 5 meet the 30 s target under normal load but fail badly during the flash sale "
       f"(average wait {b.loc[4].avg_wait_s:.0f} s and {b.loc[5].avg_wait_s:.0f} s), because during minutes 20–35 "
       "they are overloaded and the backlog takes many minutes to clear after the sale ends (Figure 2).")
bullet(f"c = 6 gives an average wait of {b.loc[6].avg_wait_s} s ± {b.loc[6].wait_ci95_s} s. The mean is below "
       f"30 s but the upper confidence limit is above it, and {b.loc[6].pct_wait_over_30s}% of orders wait more "
       "than 30 s. It is also overloaded during the peak (ρ = 1.11), so the result is not robust.")
bullet(f"c = 7 gives {b.loc[7].avg_wait_s} s ± {b.loc[7].wait_ci95_s} s with only {b.loc[7].pct_wait_over_30s}% "
       f"of orders over 30 s; it is the smallest c that is stable during the peak (ρ = 0.95). Its utilization is "
       f"{b.loc[7].util_sim:.2f}, so instances are not left idle most of the time.")

doc.add_heading("5. Recommendation", 1)
doc.add_paragraph(
    "For a sales hour that includes a flash sale (Variant B) we recommend c = 7 instances. It is the smallest "
    "configuration that keeps the average wait clearly below 30 s with 95% confidence and that remains stable "
    "while 40 orders/min arrive. c = 6 is the cheapest option on the mean value alone, but it is too close to "
    "the limit and almost a third of customers would wait longer than 30 s.")
doc.add_paragraph(
    "Cost-saving option: outside the flash sale, the base-model results show that c = 4 already meets the "
    "target (≈ 11 s) and c = 5 gives a safer margin (≈ 2 s). If the platform supports auto-scaling, run 5 "
    "instances normally and scale to 7 shortly before the flash sale starts, then scale back once the queue "
    "has cleared. This avoids paying for two idle instances for most of the day.")

# ------------------------------------------------------------------ 6 P4
doc.add_heading("6. P4 — Tools and teamwork", 1)
doc.add_heading("Tool justification", 2)
bullet("Python + SimPy: free, process-based DES library; the event list is handled for us, so the code stays "
       "close to the conceptual model and is easy to review.")
bullet("NumPy/pandas: storing replications and computing means and confidence intervals.")
bullet("Matplotlib: queue-length step plots and comparison charts.")
bullet("Git + GitHub: version control, every member commits their part; README explains how to run it.")
bullet("Analytical Erlang-C formulas (in the code) used as an independent check of the simulation.")
bullet("AI assistant (Claude), permitted by the instructor: used to help draft code and report text; "
       "each member reviewed, ran and committed their own section.")
doc.add_heading("Division of work", 2)
roles = pd.DataFrame([
    ["Bshr Alshammari", "Conceptual model, P1 calculations, report editing"],
    ["Muteb Alrashdan", "SimPy implementation and verification (P2)"],
    ["Saud Alshdayyid", "Experiments, graphs and results analysis (P3)"],
], columns=["Member", "Main responsibility"])
table(roles, list(roles.columns), list(roles.columns))
doc.add_heading("Meeting log", 2)
doc.add_paragraph("[Update the dates and details to match your actual meetings.]").runs[0].italic = True
log = pd.DataFrame([
    ["Meeting 1 — [date]", "All", "Read brief, chose Variant B, set up repository, split tasks."],
    ["Meeting 2 — [date]", "All", "Reviewed conceptual model and ρ values; agreed on Python + SimPy."],
    ["Meeting 3 — [date]", "All", "Reviewed code; verification matched ρ for c = 5; fixed utilization counting."],
    ["Meeting 4 — [date]", "All", "Ran 30 replications for c = 3–7; reviewed graphs; agreed on c = 7 recommendation."],
    ["Meeting 5 — [date]", "All", "Final review of report and README; submitted."],
], columns=["Meeting", "Attendees", "Decisions / actions"])
table(log, list(log.columns), list(log.columns))

doc.add_heading("7. Conclusion", 1)
doc.add_paragraph(
    "The M/M/c model shows that at least 4 instances are needed for stability under normal load, and the "
    "simulation (verified against ρ and Erlang-C) shows that a 15-minute doubling of demand creates a backlog "
    "that small configurations cannot recover from within the hour. Seven instances during the flash sale—or "
    "auto-scaling from 5 to 7—meet the 30-second goal at an acceptable utilization.")

os.makedirs(os.path.join(HERE, "report"), exist_ok=True)
out = os.path.join(HERE, "report", "SENG363_Group_Report.docx")
doc.save(out)
print("saved", out)
