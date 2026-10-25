#pragma once
// Pure decision logic: no Arduino headers, unit-tested on the PC (tests/test_baseline.cpp).
#include <cmath>
#include <cstdint>
#include "config.h"

// One day's accepted (resting, worn) samples.
struct DayStats {
  double hrSum;
  double tSum;
  uint16_t n;   // accepted samples
  uint16_t nT;  // of those, with a valid temperature
};

// Learned "normal". During warm-up the *M2 fields hold Welford's M2; after it they hold the EWMA variance.
struct Baseline {
  float hrMean, hrM2, tMean, tM2;
  uint16_t days, tDays;
  uint8_t hrHighDays;  // consecutive closed days with HR z >= HR_Z_TRIGGER
};

enum Level : uint8_t { LEARNING, NORMAL, WATCH, ALERT };

// What is kept in flash across reboots.
struct State {
  uint32_t magic, version;
  Baseline b;
  DayStats today;
  int32_t dayKey;     // yyyymmdd of `today`
  uint8_t lastLevel;  // result of the last closed day
};

inline bool acceptSample(float hr, uint32_t ir, float motionSd) {
  return ir >= IR_CONTACT_MIN && hr >= HR_MIN && hr <= HR_MAX && motionSd < MOTION_SD_MAX_G;
}

inline float sanitizeTemp(float t) { return (t >= TEMP_MIN && t <= TEMP_MAX) ? t : NAN; }

inline void addSample(DayStats& d, float hr, float t) {
  d.hrSum += hr;
  d.n++;
  if (!std::isnan(t)) {
    d.tSum += t;
    d.nT++;
  }
}

inline bool dayValid(const DayStats& d) { return d.n >= MIN_SAMPLES_PER_DAY; }
inline float dayHr(const DayStats& d) { return d.n ? float(d.hrSum / d.n) : NAN; }
inline float dayTemp(const DayStats& d) { return d.nT ? float(d.tSum / d.nT) : NAN; }

inline void learnStat(float& mean, float& m2, uint16_t& n, float x) {
  if (n < WARMUP_DAYS) {  // Welford
    n++;
    float delta = x - mean;
    mean += delta / n;
    m2 += delta * (x - mean);
    return;
  }
  if (n == WARMUP_DAYS) m2 /= (n - 1);  // switch M2 -> variance
  float diff = x - mean;
  mean += EWMA_ALPHA * diff;
  m2 = (1 - EWMA_ALPHA) * (m2 + EWMA_ALPHA * diff * diff);
  if (n < UINT16_MAX) n++;
}

inline float statSd(float m2, uint16_t n) {
  if (n < 2) return 0;
  return std::sqrt(n <= WARMUP_DAYS ? m2 / (n - 1) : m2);
}

inline float hrSd(const Baseline& b) { return statSd(b.hrM2, b.days); }
inline float tSd(const Baseline& b) { return statSd(b.tM2, b.tDays); }

inline void learnDay(Baseline& b, float hr, float t) {
  learnStat(b.hrMean, b.hrM2, b.days, hr);
  if (!std::isnan(t)) learnStat(b.tMean, b.tM2, b.tDays, t);
}

inline bool hrHigh(const Baseline& b, float hr) {
  return b.days >= WARMUP_DAYS && (hr - b.hrMean) / std::fmax(hrSd(b), HR_SD_FLOOR) >= HR_Z_TRIGGER;
}

// HR alone gives WATCH only on the HR_CONFIRM_DAYS-th high day in a row (today counts); with temp it is ALERT at once.
inline Level evaluate(const Baseline& b, float hr, float t) {
  if (b.days < WARMUP_DAYS || std::isnan(hr)) return LEARNING;
  bool high = hrHigh(b, hr);
  bool haveT = !std::isnan(t) && b.tDays >= WARMUP_DAYS;
  float tZ = haveT ? (t - b.tMean) / std::fmax(tSd(b), TEMP_SD_FLOOR) : 0;
  if (high && haveT && tZ >= TEMP_Z_CONFIRM) return ALERT;
  if ((high && b.hrHighDays + 1 >= HR_CONFIRM_DAYS) || tZ >= TEMP_Z_TRIGGER) return WATCH;
  return NORMAL;
}

// Close a day: evaluate it, then learn it unless it was an ALERT or one of the first FLAGGED_SKIP_DAYS
// high-HR days in a row (keeps sick days out of "normal"; a longer shift is accepted as the new normal).
// Returns false (nothing changed) if the day had too few samples.
inline bool endOfDay(Baseline& b, const DayStats& d, Level& out) {
  if (!dayValid(d)) return false;
  out = evaluate(b, dayHr(d), dayTemp(d));
  bool high = hrHigh(b, dayHr(d));
  b.hrHighDays = high ? (b.hrHighDays < UINT8_MAX ? b.hrHighDays + 1 : UINT8_MAX) : 0;
  if (out != ALERT && !(high && b.hrHighDays <= FLAGGED_SKIP_DAYS)) learnDay(b, dayHr(d), dayTemp(d));
  return true;
}

// Day keys are local dates as yyyymmdd; before NTP sync the ESP clock starts at 1970.
// 0 = no day open yet. A synced day is never closed by an unsynced clock (e.g. reboot without Wi-Fi).
inline bool dayChanged(int32_t stored, int32_t now) {
  const int32_t SYNCED = 20000101;
  if (stored == 0) return false;
  if (stored >= SYNCED && now < SYNCED) return false;
  return now != stored;
}

inline bool stateValid(const State& s) { return s.magic == STATE_MAGIC && s.version == STATE_VERSION; }

inline const char* levelName(Level l) {
  switch (l) {
    case LEARNING: return "LEARNING";
    case NORMAL: return "NORMAL";
    case WATCH: return "WATCH";
    case ALERT: return "ALERT";
  }
  return "?";
}
