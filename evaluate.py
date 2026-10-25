"""Scores the replayed warning levels: early detection of COVID-19 vs false alarms on healthy days.

Usage: .venv/bin/python evaluate.py   (after daily.py and ./replay)
Writes results/summary.md, results/onset.png, results/tradeoff.png.
"""
import os

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

EARLY = 14          # a WATCH up to this many days before symptom onset counts as early detection
LATE = 7            # ...and up to this many days after onset as detection at all
EXCL = (-21, 28)    # days around any reported illness date that are not "healthy"
FIRMWARE_Z = 2.0    # HR_Z_TRIGGER in firmware/config.h


def onsets(lab):
    """COVID onset per user: the reported symptom date closest to the first diagnosis (diagnosis if no symptoms)."""
    out = {}
    for user, g in lab[lab.category == "covid"].groupby("user"):
        sym = pd.to_datetime(g[g.kind == "symptom"].date)
        dx = pd.to_datetime(g[g.kind == "diagnosis"].date)
        if len(dx) and len(sym):
            out[user] = sym.iloc[(sym - dx.min()).abs().argmin()]
        else:
            out[user] = dx.min() if len(dx) else sym.min()
    return out


def healthy_mask(lv, lab):
    """True for days outside EXCL around every reported illness date of that user."""
    healthy = pd.Series(True, index=lv.index)
    for _, r in lab.iterrows():
        d = (lv.date - r.date).dt.days
        healthy &= ~((lv.user == r.user) & (d >= EXCL[0]) & (d <= EXCL[1]))
    return healthy


def score(lv, onset, healthy, z):
    """Detection stats for one threshold z."""
    lv = lv.assign(watch=lv.z >= z)
    rows = []
    for user, t0 in onset.items():
        g = lv[(lv.user == user) & lv.judged]
        rel = (g.date - t0).dt.days
        pre = g[(rel >= -EARLY) & (rel <= 0)]
        if pre.empty:
            continue  # still learning or no data around onset
        hit = pre[pre.watch]
        rows.append({"user": user, "days_judged": len(pre),
                     "early": not hit.empty,
                     "lead_days": int((t0 - hit.date.min()).days) if not hit.empty else None,
                     "by_late": bool(g[(rel >= -EARLY) & (rel <= LATE)].watch.any())})
    cov = pd.DataFrame(rows)
    h = lv[healthy & lv.judged]
    p = h.watch.mean()
    chance = (1 - (1 - p) ** cov.days_judged).mean()  # random alarms at the healthy rate
    return cov, p, chance


def main():
    lv = pd.read_csv("data/levels.csv", parse_dates=["date"])
    lab = pd.read_csv("data/labels.csv", parse_dates=["date"])
    lv["judged"] = lv.level != "LEARNING"
    lv["z"] = (lv.rhr - lv.base_mean) / lv.base_sd
    # The replay's WATCH must be exactly z >= 2 (HR-only: no ALERT, so baseline is threshold-independent)
    j = lv[lv.judged]
    assert ((j.z >= FIRMWARE_Z - 1e-3) == (j.level == "WATCH")).mean() > 0.999, "python z disagrees with firmware"

    healthy = healthy_mask(lv, lab)
    onset = onsets(lab)

    os.makedirs("results", exist_ok=True)
    cov, p, chance = score(lv, onset, healthy, FIRMWARE_Z)
    n_h = lv[healthy & lv.judged].user.nunique()
    lines = [
        "# Warning rule replayed on Stanford COVID-19 wearables data",
        "",
        f"Firmware settings (HR z >= {FIRMWARE_Z}, HR only):",
        "",
        f"- COVID-19 cases with judged days in the {EARLY} days before onset: **{len(cov)}** of {len(onset)}",
        f"- WATCH on or before symptom onset: **{cov.early.sum()} / {len(cov)}** ({cov.early.mean():.0%}),"
        f" median lead {cov.lead_days.median():.0f} days",
        f"- WATCH by onset + {LATE} days: {cov.by_late.sum()} / {len(cov)} ({cov.by_late.mean():.0%})",
        f"- False-alarm rate on healthy days ({n_h} people): {p:.1%} of days = **{30 * p:.1f} WATCH days / month**",
        f"- Random alarms at that rate would 'detect' {chance:.0%} of cases early",
        "",
        "## Threshold trade-off",
        "",
        "| HR z | early detection | chance level | WATCH days / month (healthy) |",
        "|---|---|---|---|",
    ]
    curve = []
    for z in [1.5, 2.0, 2.5, 3.0, 3.5, 4.0, 5.0]:
        c, pz, ch = score(lv, onset, healthy, z)
        curve.append((z, c.early.mean(), ch, 30 * pz))
        lines.append(f"| {z} | {c.early.mean():.0%} | {ch:.0%} | {30 * pz:.2f} |")
    lines += ["", "## Per case (firmware settings)", "", cov.to_markdown(index=False)]
    open("results/summary.md", "w").write("\n".join(lines) + "\n")
    print("\n".join(lines))

    # WATCH share by day relative to onset vs healthy baseline
    frames = []
    for user, t0 in onset.items():
        g = lv[(lv.user == user) & lv.judged]
        frames.append(g.assign(rel=(g.date - t0).dt.days))
    a = pd.concat(frames)
    a = a[(a.rel >= -28) & (a.rel <= 14)].groupby("rel").agg(watch=("z", lambda s: (s >= FIRMWARE_Z).mean()),
                                                             z=("z", "median"), n=("z", "size"))
    fig, ax = plt.subplots(2, 1, sharex=True, figsize=(8, 6))
    ax[0].plot(a.index, a.z, marker="o", ms=3)
    ax[0].axhline(FIRMWARE_Z, ls="--", c="grey")
    ax[0].set_ylabel("median resting-HR z")
    ax[1].bar(a.index, a.watch)
    ax[1].axhline(p, ls="--", c="red", label=f"healthy-day rate {p:.1%}")
    ax[1].set_ylabel("share of cases in WATCH")
    ax[1].set_xlabel("days from symptom onset")
    ax[1].legend()
    for x in ax:
        x.axvline(0, c="k", lw=0.8)
    fig.suptitle(f"COVID-19 cases (n={len(onset)}), warning rule replayed")
    fig.tight_layout()
    fig.savefig("results/onset.png", dpi=120)

    c = pd.DataFrame(curve, columns=["z", "det", "chance", "fa"])
    fig, ax = plt.subplots(figsize=(5, 4))
    ax.plot(c.fa, c.det, marker="o", label="warning rule")
    ax.plot(c.fa, c.chance, marker="x", ls="--", c="grey", label="random alarms")
    for r in c.itertuples():
        ax.annotate(f"z={r.z}", (r.fa, r.det), fontsize=7)
    ax.set_xlabel("WATCH days per month (healthy)")
    ax.set_ylabel("cases flagged on or before onset")
    ax.legend()
    fig.tight_layout()
    fig.savefig("results/tradeoff.png", dpi=120)


if __name__ == "__main__":
    main()
