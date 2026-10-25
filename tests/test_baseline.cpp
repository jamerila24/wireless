// Host unit tests for baseline.h: g++ -std=c++17 -I firmware tests/test_baseline.cpp
#include <cassert>
#include <cmath>
#include <cstdio>
#include <cstring>
#include "baseline.h"

static Baseline learned7() {  // 7 days alternating around hr 60±1, t 33±0.1
  Baseline b{};
  for (int i = 0; i < 7; i++) learnDay(b, i % 2 ? 61 : 59, i % 2 ? 33.1f : 32.9f);
  return b;
}

static void test_accept() {
  assert(!acceptSample(70, 1000, 0.01f));   // no contact
  assert(acceptSample(70, 80000, 0.01f));
  assert(!acceptSample(30, 80000, 0.01f));  // HR out of range
  assert(!acceptSample(70, 80000, 0.2f));   // moving
  assert(std::isnan(sanitizeTemp(20)));
  assert(sanitizeTemp(33.5f) == 33.5f);
}

static void test_day_stats() {
  DayStats d{};
  for (int i = 0; i < 11; i++) addSample(d, 60, i < 5 ? 33.0f : NAN);
  assert(!dayValid(d));
  addSample(d, 72, NAN);
  assert(dayValid(d));
  assert(std::fabs(dayHr(d) - 61.0f) < 1e-4);
  assert(std::fabs(dayTemp(d) - 33.0f) < 1e-4);  // NaN temps ignored
  DayStats empty{};
  assert(std::isnan(dayHr(empty)) && std::isnan(dayTemp(empty)));
}

static void test_evaluate() {
  Baseline b{};
  for (int i = 0; i < 6; i++) learnDay(b, 60, 33);
  assert(evaluate(b, 90, 35) == LEARNING);
  b = learned7();
  b.hrHighDays = HR_CONFIRM_DAYS - 1;  // HR already high long enough to WATCH (test_confirm_and_skip covers the wait)
  assert(std::fabs(b.hrMean - 60) < 0.2f);
  assert(evaluate(b, 61, 33.0f) == NORMAL);
  assert(evaluate(b, 70, 33.0f) == WATCH);
  assert(evaluate(b, 70, 33.5f) == ALERT);
  assert(evaluate(b, 60, 34.0f) == WATCH);
  assert(evaluate(b, 70, NAN) == WATCH);  // no temp sensor: HR-only, never ALERT
}

static void test_ewma_after_warmup() {
  Baseline b = learned7();
  float before = b.hrMean;
  learnDay(b, 70, 33);
  assert(std::fabs(b.hrMean - (before + EWMA_ALPHA * (70 - before))) < 1e-3);
  assert(b.days == 8);
}

static void test_alert_day_not_learned() {
  Baseline b = learned7();
  Baseline copy = b;
  DayStats d{};
  for (int i = 0; i < 12; i++) addSample(d, 70, 33.5f);
  Level out = NORMAL;
  assert(endOfDay(b, d, out));
  assert(out == ALERT);
  assert(b.hrHighDays == 1);
  b.hrHighDays = 0;
  assert(std::memcmp(&b, &copy, sizeof b) == 0);  // nothing learned

  DayStats normal{};
  for (int i = 0; i < 12; i++) addSample(normal, 60, 33.0f);
  assert(endOfDay(b, normal, out) && out == NORMAL && b.days == 8);

  DayStats tooShort{};
  addSample(tooShort, 60, 33.0f);
  assert(!endOfDay(b, tooShort, out) && b.days == 8);
}

static void test_state_valid() {
  State s{STATE_MAGIC, STATE_VERSION, {}, {}, 0, LEARNING};
  assert(stateValid(s));
  s.magic = 0xDEADBEEF;
  assert(!stateValid(s));
  s.magic = STATE_MAGIC;
  s.version = STATE_VERSION + 1;
  assert(!stateValid(s));
}

static void test_day_changed() {
  assert(!dayChanged(20261017, 20261017));
  assert(dayChanged(20261017, 20261018));
  assert(!dayChanged(20261017, 19700101));  // clock not synced yet after reboot: keep the real day open
  assert(dayChanged(19700101, 20261017));   // first NTP sync closes the unsynced day
  assert(dayChanged(19700101, 19700102));   // never synced: uptime-based days still roll
  assert(!dayChanged(0, 20261017));         // fresh state: just adopt today's key
}

static void test_confirm_and_skip() {
  Baseline b = learned7();
  assert(evaluate(b, 70, NAN) == (HR_CONFIRM_DAYS <= 1 ? WATCH : NORMAL));
  b.hrHighDays = HR_CONFIRM_DAYS - 1;
  assert(evaluate(b, 70, NAN) == WATCH);
  assert(evaluate(b, 70, 33.5f) == ALERT);  // temp confirms: no waiting
  b.hrHighDays = 0;

  DayStats high{};
  for (int i = 0; i < 12; i++) addSample(high, 70, NAN);
  Level out;
  for (int day = 1; day <= 5; day++) {
    Baseline before = b;
    assert(endOfDay(b, high, out));
    assert(b.hrHighDays == day || !hrHigh(before, 70));
    bool learned = b.days != before.days;
    assert(learned == (day > FLAGGED_SKIP_DAYS || !hrHigh(before, 70)));
  }
  DayStats normal{};
  for (int i = 0; i < 12; i++) addSample(normal, 60, NAN);
  endOfDay(b, normal, out);
  assert(b.hrHighDays == 0 || hrHigh(b, 60));
}

int main() {
  test_confirm_and_skip();
  test_day_changed();
  test_accept();
  test_day_stats();
  test_evaluate();
  test_ewma_after_warmup();
  test_alert_day_not_learned();
  test_state_valid();
  std::puts("all tests passed");
}
