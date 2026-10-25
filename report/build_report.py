"""Builds report/final_report.docx and .pdf from the course template and results/.

Usage: ../.venv/bin/python build_report.py <template.docx>   (run in report/, after evaluate.py and compare.py)
Needs LibreOffice (soffice) and pdftotext. Two passes: the second fills the table of contents page numbers.
"""
import copy
import datetime
import os
import re
import subprocess
import sys

import pandas as pd
from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt

NAME = ""            # filled in by the student
STUDENT_NUMBER = ""
COURSE = "521168S-3012 –"
COURSE_TITLE = "Wireless Measurements Project, Self-Study"
PROJECT = "Does a wearable early-warning rule work? Testing embedded warning logic on public COVID-19 smartwatch data"
REPO = "https://github.com/jamerila24/wireless"
R = "../results"

ABBREVIATIONS = [
    ("BLE", "Bluetooth Low Energy"),
    ("bpm", "beats per minute"),
    ("CuSum", "cumulative sum (change-detection statistic)"),
    ("ECTS", "European Credit Transfer and Accumulation System"),
    ("EWMA", "exponentially weighted moving average"),
    ("HR", "heart rate"),
    ("I2C", "Inter-Integrated Circuit (two-wire sensor bus)"),
    ("IoT / MIoT", "Internet of Things / Medical Internet of Things"),
    ("MCU", "microcontroller unit"),
    ("MDR", "EU Medical Device Regulation 2017/745"),
    ("PPG", "photoplethysmography (optical pulse measurement)"),
    ("RHR", "resting heart rate"),
    ("SD", "standard deviation"),
    ("z", "standard score: (value − baseline mean) / baseline SD"),
]

REFERENCES = [
    "Mishra T, Wang M, Metwally AA, Bogu GK, Brooks AW, Bahmani A, Alavi A, Celli A, Higgs E, Dagan-Rosenfeld O, "
    "et al. (2020) Pre-symptomatic detection of COVID-19 from smartwatch data. Nature Biomedical Engineering "
    "4: 1208–1220. doi:10.1038/s41551-020-00640-6",
    "Mishra T, et al. (2020) Supplementary Data 1 (41551_2020_640_MOESM3_ESM.xlsx) to reference [1]: symptom, "
    "diagnosis and recovery dates (Table 3) and online CuSum detection results (Tables 24–29).",
    "Stanford Healthcare Innovation Lab (2020) COVID-19 Wearables dataset. https://storage.googleapis.com/"
    "gbsc-gcp-project-ipop_public/COVID-19/COVID-19-Wearables.zip",
    "Quer G, Radin JM, Gadaleta M, Baca-Motes K, Ariniello L, Ramos E, Kheterpal V, Topol EJ, Steinhubl SR (2021) "
    "Wearable sensor data and self-reported symptoms for COVID-19 detection. Nature Medicine 27: 73–77. "
    "doi:10.1038/s41591-020-1123-x",
    "Radin JM, Wineinger NE, Topol EJ, Steinhubl SR (2020) Harnessing wearable device data to improve state-level "
    "real-time surveillance of influenza-like illness in the USA: a population-based study. The Lancet Digital "
    "Health 2(2): e85–e93. doi:10.1016/S2589-7500(19)30222-5",
    "Alavi A, Bogu GK, Wang M, Rangan ES, Brooks AW, Wang Q, Higgs E, Celli A, Mishra T, Metwally AA, et al. (2022) "
    "Real-time alerting system for COVID-19 and other stress events using wearable data. Nature Medicine 28: "
    "175–184. doi:10.1038/s41591-021-01593-2",
    "Page ES (1954) Continuous inspection schemes. Biometrika 41(1/2): 100–115.",
    "Welford BP (1962) Note on a method for calculating corrected sums of squares and products. Technometrics "
    "4(3): 419–420.",
    "Regulation (EU) 2017/745 of the European Parliament and of the Council of 5 April 2017 on medical devices. "
    "Official Journal of the European Union L 117, 5.5.2017.",
    "Maxim Integrated (2018) MAX30102 High-Sensitivity Pulse Oximeter and Heart-Rate Sensor for Wearable Health, "
    "data sheet rev. 1.",
    "Schuss C (2024) 521168S Wireless Measurements Project, lecture slides, Sessions 1–9. University of Oulu.",
]


# ---------------------------------------------------------------- content
def content(c):
    """c: dict of computed numbers. Returns a list of blocks: (kind, payload)."""
    v1, v2, cu = c["v1"], c["v2"], c["cusum"]
    B = []
    h1, h2, p = (lambda t: B.append(("h1", t))), (lambda t: B.append(("h2", t))), (lambda t: B.append(("p", t)))
    bul = lambda t: B.append(("bullet", t))

    h1("Introduction")
    p("This document is the final report for the course 521168S-3012 Wireless Measurements Project, Self-Study "
      "(10 ECTS). The course offers four kinds of topics; this project is an own topic (option d) [11]. It was "
      "chosen so that the work can be done without physical devices, while still building on the course's "
      "special topic, a Medical Internet of Things (MIoT) device.")
    p("The starting point is the course's motivating example: a COVID-19 infection where the heart rate was "
      "already *higher than usual the day before* symptoms began [11]. The natural MIoT device for that example "
      "is built on the course platform: a Wemos D1 mini (ESP8266) with a MAX30102 optical heart-rate sensor, a "
      "MAX30205 skin-temperature sensor and an accelerometer. It learns the wearer's normal resting heart rate and "
      "warns the phone over Wi-Fi when a day runs clearly higher than usual. The hard part of such a device is not "
      "the hardware but the decision: does the warning come early enough, and how often does it go off for "
      "nothing? A device worn by one person for a few weeks cannot answer either question. Both need many people "
      "and real infections.")
    p("This project answers them with public data. It takes the Stanford COVID-19 wearables dataset [1], [3] "
      "(smartwatch heart rate and steps from 118 people, 32 of them with COVID-19). The device's decision logic "
      "was written as plain C++ that runs on the ESP8266 unchanged, and the data is **replayed through that same "
      "code** on a PC. The project asks four questions:")
    bul("**Q1.** Is resting heart rate higher than usual the day before COVID-19 symptoms, as the course example "
        "suggests?")
    bul("**Q2.** How often does the warning rule warn early, and how often does it raise false alarms? Is it better "
        "than random alarms at the same rate?")
    bul("**Q3.** Which simple changes to the rule improve it, and how does it compare with the detector published "
        "with the dataset [1]?")
    bul("**Q4.** What should change in the embedded logic, and what does the answer mean for a wearable that is a "
        "gadget rather than a medical device?")
    p("Section 2 gives the background. Section 3 describes the data and the measurement chain. Section 4 covers "
      "the methods, Section 5 the results, Section 6 the discussion and Section 7 the conclusions. The code and all "
      f"result files are in the project repository [{REPO}] (Appendix A).")

    h1("Background")
    h2("The wearable and its warning rule")
    p("The device takes a 30-second reading at regular intervals. A reading is accepted only if the sensor touches the "
      "skin, the heart rate is plausible (35–200 bpm) and the wearer is still (accelerometer SD below 0.05 g). "
      "Accepted readings are therefore *resting* heart rate. At midnight the device closes the day. A day needs at "
      "least 12 accepted readings, and its value is their mean. The firmware then compares the day against a "
      "learned baseline:")
    bul("**Learning:** the first 7 valid days only build the baseline (mean and SD, Welford's method [8]).")
    bul("**Adapting:** after that, the mean and variance follow an exponentially weighted moving average (EWMA) "
        "with weight α = 0.2, so recent days count more.")
    bul("**WATCH:** heart rate z ≥ 2, i.e. at least 2 SD above the baseline (the SD has a floor of 2 bpm), or skin "
        "temperature z ≥ 2.")
    bul("**ALERT:** heart rate z ≥ 2 *and* skin temperature z ≥ 1. ALERT days are kept out of the baseline so "
        "that an illness does not become the new normal.")
    p("A WATCH or ALERT sends a push notification to the phone. All of this logic is in one header file, "
      "baseline.h, with its constants in config.h. It has no Arduino dependencies and is unit-tested on a PC. "
      "That design is what makes this project possible: the same file compiles for the microcontroller and into "
      "a PC program that can be fed with data from any source.")
    h2("Resting heart rate and infection")
    p("Resting heart rate rises with fever and with the body's immune response. Wearable data has shown this at "
      "population level for influenza-like illness [5] and for COVID-19 [4]. Mishra et al. [1] collected the "
      "dataset used here. They reported that resting heart rate rose around or before symptom onset in many "
      "COVID-19 cases, and they published two detectors. RHR-Diff is an offline method that looks at the whole "
      "record afterwards. The second is an online CuSum detector that raises alarms in real time from hourly "
      "resting-heart-rate residuals; CuSum is the classic cumulative-sum change detector [7]. A larger follow-up "
      "study turned the online approach into a real-time alerting system [6]. The CuSum alarms for every "
      "participant are in the paper's supplementary data [2], so they can be scored with exactly the same method "
      "as the warning rule (Section 4.4).")
    h2("Why a chance level is needed")
    p("An early-warning rule is usually judged by the share of cases it flags before symptom onset. On its own "
      "that number means little. Imagine a rule that raises a warning on 6% of all days at random. Over a 15-day "
      "window, it warns at least once for 1 − 0.94^15 ≈ 60% of people, sick or not. So a rule that “detects "
      "70% of cases early” may be barely better than chance. This project therefore always reports the detection "
      "rate next to the **chance level**: what random alarms at the rule's own false-alarm rate would score in the "
      "same windows. It also reports a p-value: the probability that random alarms would do at least as well.")

    h1("Data and measurement chain")
    h2("Dataset")
    p("The Stanford COVID-19 wearables dataset [3] contains Fitbit data from the study of Mishra et al. [1]: "
      "heart rate (per measurement time, in practice about once per minute or more often) and steps per minute. "
      f"It has 118 people with both files: 32 COVID-19 cases, about 15 people with other illnesses, and the rest "
      f"without a reported illness. Recordings run from a few weeks to many months per person. Dates are shifted by "
      f"a random amount per person to protect privacy, but intervals within one person stay correct. Symptom, "
      f"diagnosis and recovery dates come from Supplementary Table 3 of the paper [2]. After processing, there are "
      f"{c['n_days']:,} person-days with a valid resting-heart-rate value.")
    h2("Measurement chain: wearable design compared with the dataset")
    p("Both chains measure heart rate optically (PPG): an LED shines into the skin and a photodiode measures how "
      "much light comes back, which changes with each pulse of blood. The rest of the chain differs, as Table 1 "
      "shows. The key choice in this project is to replace the design's accelerometer test for “resting” with the "
      "definition Mishra et al. used [1]: a minute counts as resting if there were no steps in it or in the 12 "
      "minutes before. From there on, the day value, the baseline and the rule are the same code.")
    B.append(("table", ("Table 1. Measurement chain of the ESP8266 wearable design and of this replay.",
                        ["Stage", "ESP8266 wearable design", "This project (replay)"],
                        [["Sensor", "MAX30102 PPG [10], fingertip / wrist", "Fitbit PPG, wrist"],
                         ["Sensor link", "I2C to ESP8266 MCU", "inside the watch"],
                         ["Resting test", "accelerometer SD < 0.05 g over 30 s",
                          "0 steps in the minute and the 12 before [1]"],
                         ["Day value", "mean of accepted readings, ≥ 12 needed", "same, in baseline.h"],
                         ["Baseline and rule", "baseline.h + config.h on the MCU",
                          "the same files, compiled on a PC"],
                         ["Second signal", "MAX30205 skin temperature", "none in the data; daily steps tested"],
                         ["Wireless link", "Wi-Fi → push notification", "BLE → phone app → cloud → export"],
                         ["What is sent", "one decision per day", "every raw sample"]],
                        [3.2, 6.3, 6.3])))
    p("The last row is a wireless-measurement design choice. A Fitbit uploads every sample over Bluetooth Low "
      "Energy to the phone and the cloud, where the analysis runs. The wearable design does the analysis on the MCU "
      "(edge "
      "computing) and sends one short message only when there is something to report. That saves radio energy, "
      "which matters most on a battery, and keeps the health data on the device. The price is that the rule must "
      "be simple enough for a microcontroller and must be right without the cloud's help. That is why testing the "
      "exact on-device code on real data matters.")
    h2("Labels and healthy days")
    p("Some participants report several symptom dates. The COVID-19 onset is therefore taken as the reported "
      "symptom date closest to the first positive diagnosis (or the diagnosis date if there are no symptom dates). "
      "A day counts as **healthy** if it lies outside the window from 21 days before to 28 days after *any* "
      "reported illness date of that person: symptom, diagnosis or recovery, COVID-19 or other. False alarms are "
      "counted only on healthy days.")

    h1("Methods")
    h2("Replaying the firmware")
    p("A Python script (daily.py) reads the raw minute data and writes one row per person and day: resting heart "
      "rate, the number of resting minutes and the day's step total. A short C++ program (replay.cpp) includes the "
      "embedded baseline.h and config.h, feeds each person's days in order to the firmware's endOfDay() "
      "function, and writes the level the device would have shown (LEARNING, NORMAL, WATCH or ALERT) together with "
      "the baseline mean and SD the day was judged against. A day with fewer than 12 resting minutes is skipped, "
      "as on the device. Nothing in the rule is re-implemented in Python. A check in the evaluation script confirms "
      "that the replayed WATCH days are exactly the days with z ≥ 2.")
    p("Calendar days are taken from the timestamps as they are. They appear to be in UTC (one participant's sleep "
      "falls between 08 and 15 o'clock), and per-person time zones are not available. Each day still contains one "
      "full night, so the resting value is comparable from day to day.")
    h2("Scoring")
    p("The scoring follows Section 2.3. For every COVID-19 case with at least one judged day in the 14 days "
      "before onset (all 32 cases qualify), the rule counts as **early** if it alarms between 14 days before "
      "onset and the onset day. Two counting units are used:")
    bul("**Alarm days** (evaluate.py) for the first characterisation of the original rule: false-alarm rate = share "
        "of healthy days in WATCH.")
    bul("**Alarm episodes** (compare.py) for all comparisons: an episode is a run of consecutive alarm days, and "
        "only its first day counts. A user notices a new warning, not the fifth day of the same one, and the "
        "paper reports its CuSum alarms the same way. False alarms are new episodes per 30 healthy days.")
    p("The chance level for a case is 1 − (1 − q)^n, where q is the rule's healthy-day alarm rate and n is the "
      "number of judged days in that case's window. Its mean over the cases is the expected detection rate of "
      "random alarms. The p-value is P(X ≥ observed hits), where X is the number of hits from independent random "
      "alarms in each case (a Poisson-binomial distribution, computed exactly).")
    h2("Rule variants (step 1)")
    p("Four ideas were tested. Each one targets a known weakness of the original rule. To keep the device and the "
      "replay identical, each idea was added to baseline.h as a config.h option whose default leaves the original "
      "behaviour unchanged. The host unit tests check the options in several settings. Each variant is then just "
      "the same replay compiled with different -D flags:")
    bul("**2 days in a row** (HR_CONFIRM_DAYS = 2): heart rate alone gives a WATCH only on the second high day in "
        "a row. The aim is to filter out single noisy days.")
    bul(f"**Skip high days** (FLAGGED_SKIP_DAYS = {c['skip']}): the first {c['skip']} high days in a row are kept "
        "out of the baseline, so a fever does not raise the “normal” level. A longer shift is accepted as the new "
        "normal.")
    bul("**HR + steps drop:** the dataset has no skin temperature, so the day's step count (with its sign flipped, "
        "in thousands) is fed into the temperature slot. An ALERT then means “heart rate high *and* moved at "
        "least 1 SD less than usual”, and only ALERTs count as alarms.")
    bul("**Slower baseline:** EWMA α = 0.1 or 0.05 instead of 0.2, so the baseline has a longer memory "
        "(roughly 20 or 40 days instead of 10).")
    p("Each variant was run at the thresholds z = 1.5, 2, 2.5 and 3, because a change that only moves along the "
      "trade-off curve (fewer alarms, but also fewer detections) is not an improvement.")
    h2("Comparison with the published detector (step 2)")
    p("Supplementary Table 25 of [2] lists the start time of every alarm of the paper's online CuSum detector, "
      "for all participants. These alarm dates were scored with the same code as the rule variants: the same "
      "cases, onset dates, windows, healthy days and chance model. An alarm counts only if it falls on a day with "
      f"a judged resting-heart-rate value in the replay ({c['cusum_missed']} of {c['cusum_total']} alarms do not). "
      "As a sanity check, the paper's alarm rate on healthy days comes out at "
      f"{cu['fa_month']:.2f} alarms per 30 days here, against {c['paper_healthy_rate']:.2f} in the paper's own "
      "Supplementary Table 29.")
    h2("Feeding the result back into the firmware (step 3)")
    p("The best variant was chosen by the size of its lead over chance at every threshold, not by its raw "
      "detection rate. It became the new default in config.h. The firmware's host unit tests were updated and "
      "run again. The rejected options stay in baseline.h, switched off, so that every number in this report can "
      "be reproduced from the firmware files.")

    h1("Results")
    h2("Original rule")
    p(f"With the firmware settings (z ≥ 2, heart rate only), 23 of 32 COVID-19 cases (72%) have a WATCH on or "
      f"before symptom onset, with a median lead of 8 days. That looks promising until it is compared with the "
      f"false alarms. On healthy days the rule is in WATCH {c['v1_watch_share']:.1%} of the time, or "
      f"{30 * c['v1_watch_share']:.1f} days per month. Random alarms at that rate would “detect” "
      f"{c['v1_day_chance']:.0%} of the cases in the same windows. Most of the apparent early detection is chance.")
    B.append(("figure", (f"{R}/onset.png", "Figure 1. COVID-19 cases replayed through the original rule. Top: "
                         "median resting-heart-rate z by day relative to symptom onset. Bottom: share of cases in "
                         "WATCH; the dashed line is the rate on healthy days.", 14.5)))
    p("Figure 1 answers Q1. The median z is near zero until the day before onset, and it peaks at about 1.2 on the "
      "day of onset and the day after. The share of cases in WATCH is "
      f"{c['watch_d0']:.0%} on the onset day and {c['watch_d1']:.0%} the day after, against {c['v1_watch_share']:.1%} "
      f"on healthy days. The day before onset it is {c['watch_dm1']:.0%}, which is no different from a healthy day. "
      "In this data, resting heart rate is higher than usual *on* the day symptoms start, not the day before. "
      "After the peak, z falls below zero for about a week. That is a side effect of the baseline: the high days "
      "were learned into it, so the following normal days look low.")
    B.append(("figure", (f"{R}/tradeoff.png", "Figure 2. Threshold trade-off of the original rule (alarm days). "
                         "Solid: cases with a WATCH on or before onset. Dashed: random alarms at the same rate.",
                         10)))
    p("Figure 2 shows the threshold trade-off. Raising the threshold cuts false alarms, but it also cuts "
      "detection. The gap to chance never grows beyond about 20 percentage points.")
    h2("Rule variants")
    B.append(("results_table", None))
    p("Table 2 and Figure 3 compare all variants by alarm episodes. In the figure, a rule is only useful where its "
      "solid line lies above its own dotted chance line.")
    bul(f"**Original rule:** {v1['hits']}/32 early ({v1['early']:.0%}) against {v1['chance']:.0%} by chance "
        f"(p = {v1['p']:.3f}), with {v1['fa_month']:.2f} new alarms per month. It is better than chance, but not "
        "by much.")
    bul("**2 days in a row** almost never alarms (3 of 32 cases at z = 2). The rise before onset is mostly a "
        "single high day. With α = 0.2, the first high day also lifts the baseline mean and SD, so the second day "
        "rarely counts as high. The same failure shows at α = 0.1 and 0.05, so the single-day nature of the signal "
        "is the main cause.")
    bul("**Skip high days** keeps the detection rate but raises false alarms, because the baseline adapts more "
        "slowly to normal changes in a healthy person. The lead over chance shrinks.")
    bul("**HR + steps drop** is no better than chance. Steps are only slightly lower before onset (median "
        f"{c['steps_pre']:+.1f} SD in the week before) and clearly lower from about day 3 after it "
        f"({c['steps_post']:+.1f} SD). Requiring both signals mostly removes the true early alarms.")
    bul(f"**Slower baseline (α = 0.1)** keeps the same {v2['hits']}/32 ({v2['early']:.0%}) early detections, "
        f"but random alarms now reach only {v2['chance']:.0%}, so the lead over chance grows from "
        f"{v1['early'] - v1['chance']:+.0%} to {v2['early'] - v2['chance']:+.0%} (p = {v2['p']:.3f}). False alarms "
        f"fall to {v2['fa_month']:.2f} per month, and the lead over chance is at least as large at every "
        "threshold. α = 0.05 is similar at higher thresholds but loses detections at z = 2.")
    B.append(("figure", (f"{R}/compare.png", "Figure 3. Early detection against new alarms per month on healthy "
                         "days, for all variants (points: z = 1.5, 2, 2.5, 3) and the paper's CuSum detector "
                         "(star). Dotted lines and the hollow star: random alarms at the same rate.", 14.5)))
    h2("Comparison with the published CuSum detector")
    p(f"Scored the same way, the paper's online CuSum detector flags {cu['hits']}/32 cases ({cu['early']:.0%}) on "
      f"or before onset. Its chance level is {cu['chance']:.0%} (p = {cu['p']:.3f}), with {cu['fa_month']:.2f} new "
      f"alarms per month. Its lead over chance ({cu['early'] - cu['chance']:+.0%}) is about the same as the "
      f"improved warning rule ({v2['early'] - v2['chance']:+.0%}). CuSum gets that lead with about half the false "
      "alarms, because it works on hourly data and accumulates evidence over several hours or days. At a similar "
      f"false-alarm rate (z = 2.5, {c['v2_25']['fa_month']:.2f} per month), the warning rule detects "
      f"{c['v2_25']['early']:.0%} against a chance level of {c['v2_25']['chance']:.0%}. The two methods also "
      "catch partly different cases (Appendix B), so neither detects a fixed group of “easy” cases.")
    h2("Firmware update")
    p("The firmware's default EWMA_ALPHA is now 0.1 (it was 0.2). The variant options HR_CONFIRM_DAYS and "
      "FLAGGED_SKIP_DAYS are in baseline.h with defaults of 1 and 0, which switch them off. Because the stored "
      "baseline gained one byte (the count of high days in a row), STATE_VERSION was raised to 2. A device with an "
      "old saved state therefore starts a fresh 7-day learning period instead of reading a mismatched structure. "
      "The host unit tests were extended with a test for the new options. They pass with the new defaults, with "
      "the old setting, and with the options switched on. The replay reproduces the earlier results exactly when "
      "it is compiled with the old setting. The firmware could not be compiled for the ESP8266 in this "
      "no-hardware project, but the change is one constant and a one-byte field in a structure the firmware "
      "already saves and restores whole.")

    h1("Discussion")
    h2("The day-before claim")
    p("This data does not support the course example's claim that heart rate is higher *the day before* "
      "symptoms, at least not as a rule that a daily-resolution wearable can use. The signal is real, but it "
      "arrives with the symptoms. Several things may blur an earlier rise: self-reported symptom dates are often "
      "a day or two off, UTC day boundaries cut nights in the middle for some people, and averaging over a whole "
      "day dilutes a rise that starts in the evening. The paper's hourly CuSum detector reaches a similar lead "
      "over chance with fewer false alarms, which suggests that finer time resolution, not a cleverer daily rule, "
      "is the main way forward.")
    h2("Gadget or medical device")
    p("Course Session 1 asks whether an eHealth product is a gadget or a medical device [11]. Under the EU "
      "Medical Device Regulation [9], software intended to detect or predict a disease is a medical device, "
      "usually at least class IIa, and needs clinical evidence of performance. The numbers here show why that "
      "requirement exists. Even the improved rule raises more than one false alarm per month for a healthy "
      "person. It also flags many sick people only by coincidence: 45% of the cases would have been “caught” by "
      "random alarms. A product claiming to warn of COVID-19 would mislead its users. The wearable designed here "
      "stays on the gadget side only if it says no more than “higher than your usual” and states that it is not "
      "a medical device. The analysis shows that this wording is not just legal caution but an accurate "
      "description of what the measurement can support.")
    h2("Wireless measurement perspective")
    p("The replay also checks the design choice of computing on the edge. A daily resting value needs about a "
      "dozen still readings and one comparison, which is trivial for an ESP8266. Sending one decision per day "
      "instead of a sample per minute cuts radio use by orders of magnitude. The cost shows up in the results: "
      "the hourly cloud-based CuSum detector extracts more from the same signal than a once-a-day decision can. A "
      "middle way is to keep the processing on the device but evaluate hourly night-time values, which still "
      "sends nothing unless there is an alarm.")
    h2("Limitations")
    bul("32 cases is a small sample. The 95% uncertainty of a detection rate near 70% is about ±16 percentage "
        "points.")
    bul("The new default was chosen from about 30 settings tested on the same cases, so its advantage is "
        "optimistic. It is consistent at every threshold and has a simple physical reason, but it should be "
        "confirmed on independent data.")
    bul("The resting definition here (no steps) differs from the device's (accelerometer still), and a Fitbit "
        "is not a MAX30102. The replay tests the decision logic, not the wearable's sensor front end, whose accuracy "
        "is a separate measurement task.")
    bul("Skin temperature, the device's intended second signal, is not in the dataset, so the ALERT path was "
        "tested only with steps as a stand-in.")
    bul("Day boundaries are in UTC, and onset dates are self-reported.")
    h2("Future work")
    bul("Evaluate night-time hourly resting heart rate on the device, which should combine the edge-computing "
        "benefit with CuSum-like resolution.")
    bul("Test skin temperature as the confirming signal using a dataset that contains it (e.g. ring or "
        "wrist-temperature data [4], [6]).")
    bul("Build the wearable and wear it alongside a reference device to measure the accuracy of its own sensor "
        "front end.")

    h1("Conclusions")
    p("An embedded early-warning rule for an ESP8266 wearable was tested on 118 people, 32 of them with "
      "COVID-19, by running its unchanged C++ decision code on public smartwatch data. Four conclusions follow:")
    bul("Resting heart rate rises clearly on the day of symptom onset and the day after, but not on the day before.")
    bul(f"The original rule flags 72% of cases before or on onset, but random alarms at its rate would flag "
        f"{v1['chance']:.0%}. Reporting detection without a chance level would have greatly overstated the device.")
    bul("Requiring several high days, keeping high days out of the baseline, or adding a step-count drop did not "
        "help. A slower baseline (EWMA α = 0.1) did: same detection, fewer false alarms, and a lead over chance of "
        f"{v2['early'] - v2['chance']:+.0%}, as large as the published hourly CuSum detector's "
        f"({cu['early'] - cu['chance']:+.0%}), though with about twice its false alarms.")
    bul("The firmware now uses α = 0.1, with tests updated. The device remains a wellness gadget. The data shows "
        "it cannot honestly claim to predict an infection.")

    B.append(("refs", None))
    B.append(("appendix", None))
    return B


# ---------------------------------------------------------------- numbers
def numbers():
    res = pd.read_csv(f"{R}/compare.csv")
    row = lambda rule, z: res[(res.rule == rule) & ((res.z == z) if z else res.z.isna())].iloc[0].to_dict()
    lv = pd.read_csv("../data/levels.csv", parse_dates=["date"])
    lab = pd.read_csv("../data/labels.csv", parse_dates=["date"])
    sys.path.insert(0, "..")
    from evaluate import healthy_mask, onsets
    lv["z"] = (lv.rhr - lv.base_mean) / lv.base_sd
    j = lv.level != "LEARNING"
    h = healthy_mask(lv, lab) & j
    p = (lv[h].z >= 2).mean()
    on = onsets(lab)
    rel = pd.concat([lv[(lv.user == u) & j].assign(rel=(lv.date - t0).dt.days) for u, t0 in on.items()])
    share = lambda d: (rel[rel.rel == d].z >= 2).mean()
    n_pre = [((rel.user == u) & rel.rel.between(-14, 0)).sum() for u in on]
    day_chance = sum(1 - (1 - p) ** n for n in n_pre) / len(n_pre)
    # step z around onset (baseline: days -60..-15)
    d = pd.read_csv("../data/daily.csv", parse_dates=["date"])
    fr = []
    for u, t0 in on.items():
        g = d[d.user == u].assign(rel=lambda x: (x.date - t0).dt.days)
        base = g[g.rel.between(-60, -15)].steps
        if len(base) >= 7:
            fr.append(g.assign(sz=(g.steps - base.mean()) / base.std()))
    s = pd.concat(fr)
    t29 = pd.read_excel("../data/raw/supp/MOESM3.xlsx", "SuppTable29_AlarmFreqComparison", header=2)
    pa = pd.read_excel("../data/raw/supp/MOESM3.xlsx", "SuppTable25_OnlineShortTerm", header=3).iloc[:, :2].dropna()
    cmp_md = open(f"{R}/compare.md").read()
    return {
        "res": res, "v1": row("firmware v1 (α=0.2)", 2.0), "v2": row("firmware v2 (α=0.1)", 2.0),
        "v2_25": row("firmware v2 (α=0.1)", 2.5), "cusum": row("paper CuSum (hourly)", None),
        "skip": 7, "n_days": len(d), "v1_watch_share": p, "v1_day_chance": day_chance,
        "watch_d0": share(0), "watch_d1": share(1), "watch_dm1": share(-1),
        "steps_pre": s[s.rel.between(-7, -1)].groupby("rel").sz.median().median(),
        "steps_post": s[s.rel.between(3, 7)].groupby("rel").sz.median().median(),
        "paper_healthy_rate": t29[t29.caseCategory == "potential.healthy"].alarmCount.mean(),
        "cusum_total": len(pa.drop_duplicates()),
        "cusum_missed": int(re.search(r"; (\d+) fell on days", cmp_md).group(1)),
        "per_case": cmp_md.split("## Per case at z = 2 (early = True)")[1],
    }


# ---------------------------------------------------------------- docx helpers
def body_par(doc, text="", style=None, align=None, size=12, space_after=120, line=360, indent=None):
    par = doc.add_paragraph(style=style)
    pf = par.paragraph_format
    pf.space_after = Pt(space_after / 20)
    if line:
        pf.line_spacing = line / 240
    if align is not None:
        par.alignment = align
    if indent is not None:
        pf.left_indent, pf.first_line_indent = Cm(indent[0]), Cm(indent[1])
    for i, part in enumerate(re.split(r"(\*\*[^*]+\*\*|\*[^*]+\*)", text)):
        if not part:
            continue
        bold, italic = part.startswith("**"), part.startswith("*") and not part.startswith("**")
        run = par.add_run(part.strip("*") if (bold or italic) else part)
        run.bold, run.italic = bold or None, italic or None
        run.font.name, run.font.size = "Times New Roman", Pt(size)
    return par


def numbered_heading(doc, text, level):
    par = doc.add_paragraph(style=f"Heading {level}")
    numpr = OxmlElement("w:numPr")
    for tag, val in (("w:ilvl", str(level - 1)), ("w:numId", "2")):
        e = OxmlElement(tag)
        e.set(qn("w:val"), val)
        numpr.append(e)
    par._p.get_or_add_pPr().append(numpr)
    par.add_run(text)
    return par


def plain_heading(doc, text):
    """Heading 1 look without the chapter number (references, appendices)."""
    par = doc.add_paragraph(style="Heading 1")
    numpr = OxmlElement("w:numPr")
    e = OxmlElement("w:numId")
    e.set(qn("w:val"), "0")
    numpr.append(e)
    par._p.get_or_add_pPr().append(numpr)
    par.add_run(text)
    return par


def table(doc, caption, header, rows, widths_cm, size=10):
    cap = body_par(doc, caption, size=11, space_after=60, line=None)
    cap.runs[0].bold, cap.paragraph_format.keep_with_next = True, True
    t = doc.add_table(rows=1, cols=len(header))
    t.style = "TableGrid" if "TableGrid" in [s.style_id for s in doc.styles] else None
    for i, (cell, txt) in enumerate(zip(t.rows[0].cells, header)):
        cell.text = ""
        r = cell.paragraphs[0].add_run(txt)
        r.bold, r.font.size = True, Pt(size)
        shd = OxmlElement("w:shd")
        shd.set(qn("w:val"), "clear"), shd.set(qn("w:color"), "auto"), shd.set(qn("w:fill"), "D9E2F3")
        cell._tc.get_or_add_tcPr().append(shd)
    for row in rows:
        cells = t.add_row().cells
        for cell, txt in zip(cells, row):
            bold = str(txt).startswith("**")
            r = cell.paragraphs[0].add_run(str(txt).strip("*"))
            r.font.size, r.bold = Pt(size), bold or None
    for i, row in enumerate(t.rows):
        for cell, w in zip(row.cells, widths_cm):
            cell.width = Cm(w)
            for par in cell.paragraphs:  # keep the table on one page
                par.paragraph_format.keep_with_next = i < len(t.rows) - 1
    doc.add_paragraph().paragraph_format.space_after = Pt(4)


def bullet(doc, text):
    return body_par(doc, "•\t" + text, indent=(0.9, -0.6), space_after=60)


def figure(doc, path, caption, width_cm):
    par = doc.add_paragraph()
    par.alignment = WD_ALIGN_PARAGRAPH.CENTER
    par.paragraph_format.keep_with_next = True
    par.add_run().add_picture(path, width=Cm(width_cm))
    body_par(doc, caption, size=10, align=WD_ALIGN_PARAGRAPH.CENTER, line=None, space_after=240).runs[0].italic = True


def page_break(doc):
    doc.add_paragraph().add_run().add_break(WD_BREAK.PAGE)


def set_cover(doc):
    texts = {"521149S – ": COURSE + " ",
             "An introduction to computer vision methods for biomedical images": COURSE_TITLE,
             "Name:": f"Name: {NAME}", "Student number:": f"Student number: {STUDENT_NUMBER}"}
    for par in doc.paragraphs[:8]:
        full = "".join(r.text for r in par.runs)
        if full in texts:
            par.runs[0].text = texts[full]
            for r in par.runs[1:]:
                r.text = ""
        if full == "Final Report":
            sub = copy.deepcopy(par._p)
            par._p.addnext(sub)
    # project title under "Final Report"
    for i, par in enumerate(doc.paragraphs[:9]):
        if "".join(r.text for r in par.runs) == "Final Report" and i + 1 < len(doc.paragraphs):
            nxt = doc.paragraphs[i + 1]
            if "".join(r.text for r in nxt.runs) == "Final Report":
                nxt.runs[0].text, nxt.runs[1].text = PROJECT, ""
                for r in nxt.runs:
                    r.bold, r.font.size = False, Pt(16)
                nxt.paragraph_format.space_before, nxt.paragraph_format.space_after = Pt(0), Pt(36)
            break


def fill_abbreviations(doc):
    t = doc.tables[0]
    while len(t.rows) < len(ABBREVIATIONS):
        t._tbl.append(copy.deepcopy(t.rows[-1]._tr))
    for row, (a, b) in zip(t.rows, ABBREVIATIONS):
        row.cells[0].paragraphs[0].add_run(a)
        row.cells[1].paragraphs[0].add_run(b)


def strip_after_toc_title(doc):
    body = doc.element.body
    started = False
    for el in list(body):
        if started and el.tag != qn("w:sectPr"):
            body.remove(el)
        if el.tag == qn("w:p") and "TABLE OF CONTENTS" in "".join(el.itertext()):
            started = True


def add_page_numbers(doc):
    sec = doc.sections[0]
    sec.different_first_page_header_footer = True  # no number on the cover
    par = sec.footer.paragraphs[0] if sec.footer.paragraphs else sec.footer.add_paragraph()
    par.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = par.add_run()
    for kind, text in (("begin", None), (None, "PAGE"), ("end", None)):
        if kind:
            e = OxmlElement("w:fldChar")
            e.set(qn("w:fldCharType"), kind)
        else:
            e = OxmlElement("w:instrText")
            e.set(qn("xml:space"), "preserve")
            e.text = text
        run._r.append(e)


def toc(doc, entries, pages):
    for num, title, level in entries:
        par = doc.add_paragraph(style=f"TOC{level}")
        tabs = par.paragraph_format.tab_stops
        from docx.enum.text import WD_TAB_ALIGNMENT, WD_TAB_LEADER
        tabs.add_tab_stop(Cm(0.8 if level == 1 else 1.8))
        tabs.add_tab_stop(Cm(17.4), WD_TAB_ALIGNMENT.RIGHT, WD_TAB_LEADER.DOTS)
        par.paragraph_format.left_indent = Cm(0 if level == 1 else 0.8)
        par.add_run(f"{num}\t{title}\t{pages.get(title, '')}")


# ---------------------------------------------------------------- build
def build(template, c, pages):
    doc = Document(template)
    cp = doc.core_properties  # the template carries another document's metadata
    cp.title, cp.subject, cp.author, cp.last_modified_by = PROJECT, COURSE_TITLE, NAME, NAME
    cp.language, cp.revision = "en-US", 1
    cp.created = cp.modified = cp.last_printed = datetime.datetime.now()
    set_cover(doc)
    fill_abbreviations(doc)
    strip_after_toc_title(doc)
    add_page_numbers(doc)
    blocks = content(c)
    entries, n1, n2 = [], 0, 0
    for kind, payload in blocks:
        if kind == "h1":
            n1, n2 = n1 + 1, 0
            entries.append((str(n1), payload.upper(), 1))
        elif kind == "h2":
            n2 += 1
            entries.append((f"{n1}.{n2}", payload, 2))
    entries += [("", "REFERENCES", 1), ("A", "APPENDIX A: REPRODUCING THE RESULTS", 1),
                ("B", "APPENDIX B: PER-CASE RESULTS", 1)]
    toc(doc, entries, pages)
    page_break(doc)
    for kind, payload in blocks:
        if kind == "h1":
            numbered_heading(doc, payload.upper(), 1)
        elif kind == "h2":
            numbered_heading(doc, payload, 2)
        elif kind == "p":
            body_par(doc, payload)
        elif kind == "bullet":
            bullet(doc, payload)
        elif kind == "table":
            table(doc, *payload)
        elif kind == "figure":
            figure(doc, *payload)
        elif kind == "results_table":
            res = c["res"]
            rows = []
            for r in res.itertuples():
                if r.rule.startswith(("firmware", "paper")) or r.z == 2.0:
                    z = "" if pd.isna(r.z) else f"{r.z:g}"
                    bold = "**" if r.rule.startswith("firmware v2") and r.z == 2.0 else ""
                    rows.append([bold + r.rule, z, f"{bold}{r.hits}/{r.cases} ({r.early:.0%})",
                                 f"{r.chance:.0%}", f"{bold}{r.early - r.chance:+.0%}", f"{r.p:.3f}",
                                 f"{r.fa_month:.2f}"])
            table(doc, "Table 2. Rule variants and the paper's CuSum detector, scored by alarm episodes against "
                       "chance (the original and new firmware at all thresholds, the other variants at z = 2; all "
                       "thresholds are in results/compare.md). Early: a new alarm 0–14 days before onset.",
                  ["Rule", "z", "Early", "Chance", "Lift", "p", "False alarms / month"], rows,
                  [4.6, 1.0, 2.8, 1.8, 1.6, 1.6, 2.6])
        elif kind == "refs":
            page_break(doc)
            plain_heading(doc, "REFERENCES")
            for ref in REFERENCES:
                par = doc.add_paragraph(style="References")
                numpr = OxmlElement("w:numPr")
                for tag, val in (("w:ilvl", "0"), ("w:numId", "3")):
                    e = OxmlElement(tag)
                    e.set(qn("w:val"), val)
                    numpr.append(e)
                par._p.get_or_add_pPr().append(numpr)
                par.paragraph_format.space_after = Pt(6)
                par.add_run(ref)
        elif kind == "appendix":
            page_break(doc)
            plain_heading(doc, "APPENDIX A: REPRODUCING THE RESULTS")
            body_par(doc, f"All code is in the project repository {REPO}. The README there lists the exact "
                          "commands: download the dataset and the supplementary file, run the firmware unit "
                          "tests, build the daily values (daily.py), replay the original firmware (replay.cpp), "
                          "and run evaluate.py and compare.py. The firmware files baseline.h and config.h in "
                          "the repository are the code the microcontroller would run. The whole pipeline runs in about "
                          "two minutes on a laptop.")
            table(doc, "Table A1. Files in the repository.", ["File", "Purpose"],
                  [["firmware/baseline.h, config.h", "embedded decision logic and constants"],
                   ["tests/test_baseline.cpp", "firmware host unit tests"],
                   ["daily.py", "raw minutes → daily resting HR, resting minutes, steps; labels"],
                   ["replay.cpp", "runs the days through baseline.h"],
                   ["evaluate.py", "original rule: alarm days, Figures 1–2"],
                   ["compare.py", "variants and CuSum by alarm episodes: Table 2, Figure 3"],
                   ["report/build_report.py", "builds this report from the results"]], [6.0, 10.0])
            page_break(doc)
            plain_heading(doc, "APPENDIX B: PER-CASE RESULTS")
            body_par(doc, "Early detection (a new alarm 0–14 days before onset) for each COVID-19 case at z = 2. "
                          "1 = detected. Participant IDs are the dataset's pseudonyms.")
            lines = [l for l in c["per_case"].strip().splitlines() if l.startswith("|") and not l.startswith("|:")]
            hdr = [h.strip() for h in lines[0].strip("|").split("|")]
            hdr = [h.replace("firmware ", "fw ").replace(" (hourly)", "") for h in hdr]
            rows = [[x.strip() for x in l.strip("|").split("|")] for l in lines[1:]]
            table(doc, "Table B1. Per-case early detection at z = 2.", hdr, rows,
                  [2.2, 2.1, 1.9, 1.9, 1.9, 1.9, 1.7, 2.1, 1.9], size=8)
    return doc


def render(docx_path):
    out = os.path.dirname(os.path.abspath(docx_path))
    subprocess.run(["soffice", "--headless", "--convert-to", "pdf", "--outdir", out, docx_path], check=True,
                   capture_output=True)
    return docx_path[:-5] + ".pdf"


def heading_pages(pdf, titles):
    txt = subprocess.run(["pdftotext", "-layout", pdf, "-"], capture_output=True, text=True, check=True).stdout
    pages = {}
    for i, page in enumerate(txt.split("\f")[3:], start=4):  # skip cover, abbreviations, contents
        for t in titles:
            if t not in pages and re.search(r"^\s*(\d+(\.\d+)?\s+)?" + re.escape(t) + r"\s*$", page, re.M):
                pages[t] = i
    return pages


if __name__ == "__main__":
    template = sys.argv[1]
    c = numbers()
    out = "final_report.docx"
    build(template, c, {}).save(out)
    pdf = render(out)
    titles = [t if k == "h2" else t.upper() for k, t in content(c) if k in ("h1", "h2")]
    titles += ["REFERENCES", "APPENDIX A: REPRODUCING THE RESULTS", "APPENDIX B: PER-CASE RESULTS"]
    pages = heading_pages(pdf, titles)
    missing = [t for t in titles if t not in pages]
    build(template, c, pages).save(out)
    render(out)
    print("pages:", pages)
    print("missing from contents:", missing)
