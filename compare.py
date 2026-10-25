"""Steps 1-2: improved warning rules and the paper's CuSum detector, all scored the same way against chance.

Usage: .venv/bin/python compare.py   (after daily.py)
Rebuilds the replay per variant with -D overrides of firmware/config.h, so every rule runs the same embedded baseline.h.
Writes results/compare.md, results/compare.png, results/compare.csv.

Scoring is per alarm *episode* (a run of alarm days), because that is what a user sees as one new warning and
what the paper's CuSum reports:
- early: an episode starts between EARLY days before and the day of symptom onset
- false alarms: episode starts per 30 healthy judged days
- chance: P(>= 1 random start in the case's judged pre-onset days) at the healthy start rate
- p: probability that random starts at that rate hit at least as many cases (Poisson-binomial)
"""
import os
import subprocess

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from evaluate import EARLY, LATE, healthy_mask, onsets

FW = "firmware"
SUPP = "data/raw/supp/MOESM3.xlsx"
SKIP = 7  # a week of high HR kept out of the baseline: longer than most illness peaks, short enough to adapt
V1 = "-DEWMA_ALPHA=0.2f"  # original firmware baseline speed
VARIANTS = {  # name: (-D flags, use steps, alarm levels)
    "firmware v1 (α=0.2)": (f"{V1} -DHR_CONFIRM_DAYS=1 -DFLAGGED_SKIP_DAYS=0", False, {"WATCH", "ALERT"}),
    "2 days in a row": (f"{V1} -DHR_CONFIRM_DAYS=2 -DFLAGGED_SKIP_DAYS=0", False, {"WATCH", "ALERT"}),
    "skip high days": (f"{V1} -DHR_CONFIRM_DAYS=1 -DFLAGGED_SKIP_DAYS={SKIP}", False, {"WATCH", "ALERT"}),
    "2 days + skip": (f"{V1} -DHR_CONFIRM_DAYS=2 -DFLAGGED_SKIP_DAYS={SKIP}", False, {"WATCH", "ALERT"}),
    "HR + steps drop": (f"{V1} -DHR_CONFIRM_DAYS=1 -DFLAGGED_SKIP_DAYS={SKIP}", True, {"ALERT"}),
    "α=0.05": ("-DEWMA_ALPHA=0.05f -DHR_CONFIRM_DAYS=1 -DFLAGGED_SKIP_DAYS=0", False, {"WATCH", "ALERT"}),
    "firmware v2 (α=0.1)": ("-DEWMA_ALPHA=0.1f -DHR_CONFIRM_DAYS=1 -DFLAGGED_SKIP_DAYS=0", False, {"WATCH", "ALERT"}),
}
ZS = [1.5, 2.0, 2.5, 3.0]


def replay(flags, z, steps):
    exe = "data/replay_variant"
    subprocess.run(f"g++ -O2 -std=c++17 -DHR_Z_TRIGGER={z}f {flags} -I {FW} replay.cpp -o {exe}",
                   shell=True, check=True)
    with open("data/daily.csv") as f:
        out = subprocess.run([exe] + (["--steps"] if steps else []), stdin=f, capture_output=True, text=True,
                             check=True).stdout
    from io import StringIO
    lv = pd.read_csv(StringIO(out), parse_dates=["date"])
    return lv[lv.level != "LEARNING"].reset_index(drop=True)


def starts(lv, alarm_levels):
    """Mark the first day of each alarm episode (previous judged day of the same user not in alarm)."""
    a = lv.level.isin(alarm_levels)
    prev = a.groupby(lv.user).shift(fill_value=False)
    return a & ~prev


def poisson_binomial_sf(ps, k):
    """P(X >= k) for X = sum of independent Bernoulli(ps)."""
    dist = np.zeros(len(ps) + 1)
    dist[0] = 1
    for p in ps:
        dist[1:] = dist[1:] * (1 - p) + dist[:-1] * p
        dist[0] *= 1 - p
    return dist[k:].sum()


def score(lv, start, onset, healthy):
    """lv: judged days; start: bool Series of episode starts aligned with lv; healthy: aligned bool Series."""
    q = start[healthy].mean()
    rows = []
    for user, t0 in onset.items():
        m = (lv.user == user).to_numpy()
        rel = (lv.date[m] - t0).dt.days
        pre = (rel >= -EARLY) & (rel <= 0)
        if not pre.any():
            continue
        s = start[m]
        hits = rel[pre & s]
        rows.append({"user": user, "n_pre": int(pre.sum()), "early": bool(len(hits)),
                     "lead_days": int(-hits.min()) if len(hits) else None,
                     "by_late": bool((s & (rel >= -EARLY) & (rel <= LATE)).any())})
    cov = pd.DataFrame(rows)
    ps = 1 - (1 - q) ** cov.n_pre
    return {"cases": len(cov), "early": cov.early.mean(), "hits": int(cov.early.sum()),
            "by_late": cov.by_late.mean(), "lead_median": cov.lead_days.median(),
            "chance": ps.mean(), "p": poisson_binomial_sf(ps.to_numpy(), int(cov.early.sum())),
            "fa_month": 30 * q}, cov


def paper_alarms():
    """Alarm start dates of the paper's online CuSum detector (Supplementary Table 25, short-term data, all cases)."""
    d = pd.read_excel(SUPP, sheet_name="SuppTable25_OnlineShortTerm", header=3).iloc[:, :2].dropna()
    d.columns = ["user", "time"]
    d["user"] = d.user.str.split("_").str[0]  # AA0HAI1_2 -> AA0HAI1 (several illness episodes)
    return d.assign(date=pd.to_datetime(d.time).dt.normalize())[["user", "date"]].drop_duplicates()


def _selfcheck():
    assert abs(poisson_binomial_sf(np.array([0.5, 0.5]), 1) - 0.75) < 1e-12
    lv = pd.DataFrame({"user": list("aaaab"), "level": ["WATCH", "WATCH", "NORMAL", "WATCH", "WATCH"]})
    assert list(starts(lv, {"WATCH"})) == [True, False, False, True, True]


def main():
    _selfcheck()
    lab = pd.read_csv("data/labels.csv", parse_dates=["date"])
    onset = onsets(lab)
    rows, cases = [], {}
    for name, (flags, steps, levels) in VARIANTS.items():
        for z in ZS:
            lv = replay(flags, z, steps)
            r, cov = score(lv, starts(lv, levels), onset, healthy_mask(lv, lab))
            rows.append({"rule": name, "z": z, **r})
            if z == 2.0:
                cases[name] = cov.set_index("user").early

    # Paper's CuSum, scored on the same judged days (firmware-v1 replay at z=2 gives the day grid)
    lv = replay(VARIANTS["firmware v1 (α=0.2)"][0], 2.0, False)
    pa = paper_alarms()
    key = lv.user + lv.date.dt.strftime("%Y-%m-%d")
    start = key.isin(set(pa.user + pa.date.dt.strftime("%Y-%m-%d")))
    r, cov = score(lv, start, onset, healthy_mask(lv, lab))
    rows.append({"rule": "paper CuSum (hourly)", "z": None, **r})
    cases["paper CuSum (hourly)"] = cov.set_index("user").early
    missed = len(pa) - start.sum()  # alarms on days without a judged resting-HR value here

    res = pd.DataFrame(rows)
    os.makedirs("results", exist_ok=True)
    res.to_csv("results/compare.csv", index=False)
    t = res.assign(**{
        "z": res.z.map(lambda v: "" if pd.isna(v) else f"{v}"),
        "early": [f"{h}/{c} ({e:.0%})" for h, c, e in zip(res.hits, res.cases, res.early)],
        "chance": res.chance.map("{:.0%}".format),
        "lift": (res.early - res.chance).map("{:+.0%}".format),
        "p": res.p.map("{:.3f}".format),
        "by onset+7": res.by_late.map("{:.0%}".format),
        "median lead": res.lead_median.map(lambda v: "" if pd.isna(v) else f"{v:.0f} d"),
        "false alarms / month": res.fa_month.map("{:.2f}".format),
    })[["rule", "z", "early", "chance", "lift", "p", "by onset+7", "median lead", "false alarms / month"]]
    lines = [
        "# Improved rules and the paper's detector, scored against chance",
        "",
        f"Alarm episodes; early = an episode starts in the {EARLY} days before symptom onset (or on it);",
        "chance = random episode starts at the same healthy-day rate; p = chance of doing at least as well at random.",
        f"Skip = first {SKIP} high-HR days in a row kept out of the baseline. HR + steps drop alarms only on ALERT"
        " (HR high and daily steps >= 1 SD below normal).",
        f"Paper CuSum: {len(pa)} alarm starts from Supplementary Table 25; {missed} fell on days without a judged"
        " resting-HR value here and are not counted.",
        "",
        t.to_markdown(index=False),
        "",
        "## Per case at z = 2 (early = True)",
        "",
        pd.DataFrame(cases).fillna(False).astype(bool).to_markdown(),
    ]
    open("results/compare.md", "w").write("\n".join(lines) + "\n")
    print("\n".join(lines[:9 + len(t)]))

    fig, ax = plt.subplots(figsize=(6.5, 4.5))
    for i, (name, g) in enumerate(res[res.z.notna()].groupby("rule", sort=False)):
        line, = ax.plot(g.fa_month, g.early, marker="o", label=name)
        ax.plot(g.fa_month, g.chance, ls=":", c=line.get_color(), lw=1)
        if i == 0:
            for r in g.itertuples():
                ax.annotate(f"z={r.z}", (r.fa_month, r.early), fontsize=7, xytext=(3, 3), textcoords="offset points")
    p = res[res.z.isna()].iloc[0]
    ax.plot(p.fa_month, p.early, marker="*", ms=14, c="k", ls="none", label="paper CuSum")
    ax.plot(p.fa_month, p.chance, marker="*", ms=10, mfc="none", c="k", ls="none")
    ax.set_xlabel("new alarms per month on healthy days")
    ax.set_ylabel("COVID-19 cases with a new alarm ≤ onset")
    ax.set_title("Solid: rule. Dotted / hollow star: random alarms at the same rate", fontsize=9)
    ax.legend(fontsize=8)
    fig.tight_layout()
    fig.savefig("results/compare.png", dpi=150)


if __name__ == "__main__":
    main()
