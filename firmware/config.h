#pragma once
// All tunable values in one place. Pure constants: also compiled by the host tests.

// --- Sample acceptance ---
#define IR_CONTACT_MIN        50000UL  // MAX30102 IR count below this = no finger/skin contact
#define HR_MIN                35.0f
#define HR_MAX                200.0f
#define MOTION_SD_MAX_G       0.05f    // accel-magnitude SD over the window; above = moving, not resting
#define TEMP_MIN              25.0f
#define TEMP_MAX              42.0f

// --- Baseline + alert rule ---
#define MIN_SAMPLES_PER_DAY   12
#define WARMUP_DAYS           7        // learning period before any alert
#ifndef EWMA_ALPHA
#define EWMA_ALPHA            0.1f     // v2: was 0.2; slower baseline, fewer false alarms (covid-replay)
#endif
#define HR_SD_FLOOR           2.0f     // bpm
#define TEMP_SD_FLOOR         0.2f     // degC
#ifndef HR_Z_TRIGGER                   // #ifndef: covid-replay sweeps these with -D
#define HR_Z_TRIGGER          2.0f
#endif
#ifndef HR_CONFIRM_DAYS
#define HR_CONFIRM_DAYS       1        // high-HR days in a row before WATCH
#endif
#ifndef FLAGGED_SKIP_DAYS
#define FLAGGED_SKIP_DAYS     0        // high-HR days in a row kept out of the baseline
#endif
#define TEMP_Z_CONFIRM        1.0f     // with HR trigger -> ALERT
#define TEMP_Z_TRIGGER        2.0f     // alone -> WATCH

// --- Persistence ---
#define STATE_MAGIC           0x52504C59UL
#define STATE_VERSION         2  // 2: Baseline.hrHighDays
