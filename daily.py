"""Raw Fitbit minutes -> one resting-HR value per day, plus illness labels.

Usage: .venv/bin/python daily.py
Writes data/daily.csv (user,date,rhr,n,steps) and data/labels.csv (user,category,kind,date).
"""
import ast
import glob
import os

import pandas as pd

RAW = "data/raw/COVID-19-Wearables"
SUPP = "data/raw/supp/MOESM3.xlsx"
STILL_MIN = 12  # Mishra et al.: resting = no steps in this minute and the 12 before


def resting_minutes(hr, steps):
    """HR minutes with zero steps in that minute and the STILL_MIN before. Missing steps = not resting."""
    hr = hr.groupby("datetime")["heartrate"].mean()
    s = steps.groupby("datetime")["steps"].sum()
    grid = pd.date_range(s.index.min(), s.index.max(), freq="min")
    moved = s.reindex(grid).rolling(STILL_MIN + 1, min_periods=STILL_MIN + 1).sum()
    still = moved[moved == 0].index
    return hr[hr.index.isin(still)]


def daily(hr_rest, steps):
    g = hr_rest.groupby(hr_rest.index.date)
    st = steps.groupby(steps.datetime.dt.date)["steps"].sum()
    d = pd.DataFrame({"rhr": g.mean(), "n": g.size()})
    return d.assign(steps=st.reindex(d.index).fillna(0).astype(int)).rename_axis("date").reset_index()


def labels():
    d = pd.read_excel(SUPP, sheet_name="SuppTable3_Fig2a_COVID-19", header=3)
    cols = {"Symptom_dates": "symptom", "covid_diagnosis_dates": "diagnosis", "recovery_dates": "recovery"}
    rows = []
    for _, r in d.iterrows():
        user = r["ParticipantID"].split("_")[0]  # AA0HAI1_Illness_1 -> AA0HAI1
        cat = "covid" if r["Category"] == "COVID-19" else "other"
        for col, kind in cols.items():
            # cells are Python reprs like "[Timestamp('2026-07-14 00:00:00'), NaT]"
            for x in ast.literal_eval(r[col].replace("Timestamp(", "(").replace("NaT", "None")):
                if x:
                    rows.append((user, cat, kind, x[:10]))
    return pd.DataFrame(rows, columns=["user", "category", "kind", "date"])


def _selfcheck():
    t = pd.date_range("2020-01-01 00:00", periods=30, freq="min")
    steps = pd.DataFrame({"datetime": t, "steps": [0] * 30})
    steps.loc[5, "steps"] = 10  # walking at minute 5 -> minutes 5..17 are not resting
    hr = pd.DataFrame({"datetime": t, "heartrate": range(30)})
    r = resting_minutes(hr, steps)
    assert list(r.values) == list(range(18, 30)), list(r.values)  # 0..11 lack history, 5..17 see the walk


if __name__ == "__main__":
    _selfcheck()
    labels().to_csv("data/labels.csv", index=False)
    out = []
    for f in sorted(glob.glob(f"{RAW}/*_hr.csv")):
        user = os.path.basename(f).split("_")[0]
        sf = f"{RAW}/{user}_steps.csv"
        if not os.path.exists(sf):
            print("no steps, skipped:", user)
            continue
        hr = pd.read_csv(f, parse_dates=["datetime"])
        steps = pd.read_csv(sf, parse_dates=["datetime"])
        d = daily(resting_minutes(hr, steps), steps)
        d.insert(0, "user", user)
        out.append(d)
        print(user, len(d), "days")
    pd.concat(out).to_csv("data/daily.csv", index=False, float_format="%.2f")
