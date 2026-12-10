"""
SENG 363 Group Project - Discrete-event simulation of the Order Module.

Model: M/M/c queue (Poisson arrivals, exponential service, c identical instances, FIFO).
Variants (choose with --variant):
    base : plain M/M/c
    A    : payment validation as a second queue after order processing
    B    : arrival rate doubles for 15 minutes during a flash sale   (team's chosen variant)
    C    : each instance fails 1% of the time and needs 2 minutes to restart

Time unit: minutes.

Author: Muteb Alrashdan (202304115)
Part:   P2 - DES implementation and verification.
AI assistance (Claude) was used to draft this code, as permitted by the instructor.
"""
import argparse
import math
import random

import simpy

# ------------------------- default parameters -------------------------
LAMBDA = 20.0            # orders per minute
MU = 6.0                 # orders per minute per instance
SIM_TIME = 60.0          # simulated minutes per replication
WAIT_TARGET = 0.5        # 30 seconds expressed in minutes

FLASH_START, FLASH_END = 20.0, 35.0    # Variant B: 15-minute flash sale window
FLASH_FACTOR = 2.0                     # arrival rate doubles

FAIL_PROB = 0.01         # Variant C: probability an order completion triggers a failure
RESTART_TIME = 2.0       # Variant C: minutes to restart a failed instance

PAY_SERVERS = 1          # Variant A: payment validation servers
PAY_MU = 30.0            # Variant A: payments validated per minute per server


class OrderModule:
    """Holds the state variables and statistics of one replication."""

    def __init__(self, env, c, variant, rng, sim_time=SIM_TIME):
        self.env = env
        self.sim_time = sim_time
        self.c = c
        self.variant = variant
        self.rng = rng
        # state variables
        self.servers = simpy.Resource(env, capacity=c)
        self.payment = simpy.Resource(env, capacity=PAY_SERVERS) if variant == "A" else None
        # statistics
        self.waits = []                 # time each order waited in the order queue
        self.pay_waits = []             # Variant A: wait in payment queue
        self.system_times = []          # arrival -> leaves module
        self.busy_time = 0.0            # total server-minutes spent processing
        self.down_time = 0.0            # Variant C: server-minutes spent restarting
        self.failures = 0
        self.arrivals = 0
        self.q_trace = [(0.0, 0)]       # (time, queue length) after every change
        self.max_q = 0
        self._q_area = 0.0
        self._last_t = 0.0

    # ---- queue-length bookkeeping (time-weighted) ----
    def _record_queue(self):
        now = self.env.now
        q = len(self.servers.queue)
        self._q_area += self.q_trace[-1][1] * (now - self._last_t)
        self._last_t = now
        self.q_trace.append((now, q))
        self.max_q = max(self.max_q, q)

    def arrival_rate(self, t):
        if self.variant == "B" and FLASH_START <= t < FLASH_END:
            return LAMBDA * FLASH_FACTOR
        return LAMBDA

    # ---- event: ARRIVAL generator ----
    def arrivals_process(self):
        i = 0
        while True:
            # Exponential inter-arrival time. For the piecewise-constant rate in Variant B we
            # use thinning against the maximum rate, which gives an exact non-homogeneous Poisson process.
            lam_max = LAMBDA * (FLASH_FACTOR if self.variant == "B" else 1.0)
            while True:
                yield self.env.timeout(self.rng.expovariate(lam_max))
                if self.rng.random() <= self.arrival_rate(self.env.now) / lam_max:
                    break
            i += 1
            self.arrivals += 1
            self.env.process(self.order(i))

    # ---- events: START SERVICE, END SERVICE (and FAILURE/RESTART, PAYMENT) ----
    def order(self, oid):
        t_arrive = self.env.now
        req = self.servers.request()
        self._record_queue()                       # order may have joined the queue
        yield req                                  # START SERVICE event
        self._record_queue()                       # order left the queue
        self.waits.append(self.env.now - t_arrive)

        service = self.rng.expovariate(MU)
        # count busy time inside the observation window only (orders still in service at T count partially)
        self.busy_time += max(0.0, min(service, self.sim_time - self.env.now))
        yield self.env.timeout(service)            # END SERVICE event

        if self.variant == "C" and self.rng.random() < FAIL_PROB:
            # FAILURE event: instance stays unavailable for RESTART_TIME, then RESTART event
            self.failures += 1
            yield self.env.timeout(RESTART_TIME)
            self.down_time += RESTART_TIME
        self.servers.release(req)

        if self.variant == "A":
            t_pay = self.env.now
            with self.payment.request() as preq:
                yield preq
                self.pay_waits.append(self.env.now - t_pay)
                yield self.env.timeout(self.rng.expovariate(PAY_MU))

        self.system_times.append(self.env.now - t_arrive)

    def finish(self, sim_time):
        # close the time-weighted queue integral at the end of the run
        self._q_area += self.q_trace[-1][1] * (sim_time - self._last_t)
        self.q_trace.append((sim_time, self.q_trace[-1][1]))


def run_replication(c, variant="base", seed=0, sim_time=SIM_TIME):
    """Run one replication and return a dict of performance measures."""
    rng = random.Random(seed)
    env = simpy.Environment()
    m = OrderModule(env, c, variant, rng, sim_time)
    env.process(m.arrivals_process())
    env.run(until=sim_time)
    m.finish(sim_time)

    in_service = m.servers.count
    util = min(1.0, m.busy_time / (c * sim_time))
    waits = m.waits
    return {
        "c": c,
        "variant": variant,
        "seed": seed,
        "arrivals": m.arrivals,
        "served": len(waits),
        "avg_wait_min": sum(waits) / len(waits) if waits else 0.0,
        "p_wait_over_30s": sum(w > WAIT_TARGET for w in waits) / len(waits) if waits else 0.0,
        "max_queue": m.max_q,
        "avg_queue": m._q_area / sim_time,
        "utilization": util,
        "left_in_queue": len(m.servers.queue),
        "in_service_at_end": in_service,
        "failures": m.failures,
        "avg_pay_wait_min": (sum(m.pay_waits) / len(m.pay_waits)) if m.pay_waits else 0.0,
        "avg_system_min": (sum(m.system_times) / len(m.system_times)) if m.system_times else 0.0,
        "q_trace": m.q_trace,
    }


# ------------------------- analytical M/M/c (verification) -------------------------
def mmc_analytic(lam, mu, c):
    """Erlang-C formulas. Returns rho, P(wait), Lq, Wq (minutes) or None if unstable."""
    rho = lam / (c * mu)
    if rho >= 1:
        return {"rho": rho, "stable": False}
    a = lam / mu
    s = sum(a ** k / math.factorial(k) for k in range(c))
    last = a ** c / (math.factorial(c) * (1 - rho))
    p0 = 1.0 / (s + last)
    p_wait = last * p0
    lq = p_wait * rho / (1 - rho)
    wq = lq / lam
    return {"rho": rho, "stable": True, "p_wait": p_wait, "Lq": lq, "Wq": wq}


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="Order Module DES (single replication)")
    ap.add_argument("-c", type=int, default=5, help="number of service instances")
    ap.add_argument("--variant", default="base", choices=["base", "A", "B", "C"])
    ap.add_argument("--seed", type=int, default=1)
    args = ap.parse_args()
    r = run_replication(args.c, args.variant, args.seed)
    r.pop("q_trace")
    for k, v in r.items():
        print(f"{k:>18}: {v:.4f}" if isinstance(v, float) else f"{k:>18}: {v}")
