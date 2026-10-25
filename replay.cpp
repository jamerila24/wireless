// Replays daily resting HR through the embedded warning logic (firmware/baseline.h), unchanged.
// Build: g++ -O2 -std=c++17 -I firmware replay.cpp -o replay
// Run:   ./replay [--steps] < data/daily.csv > data/levels.csv
// Input rows: user,date,rhr,n,steps (sorted by user, then date). No skin temp in the data, so HR only (never ALERT),
// unless --steps: then minus daily steps (thousands) fills the temperature slot, so "temp high" = "moved less".
#include <cmath>
#include <cstdio>
#include <iostream>
#include <sstream>
#include <string>
#include "baseline.h"

int main(int argc, char** argv) {
  bool useSteps = argc > 1 && std::string(argv[1]) == "--steps";
  std::string line, user, date, cur;
  std::getline(std::cin, line);  // header
  std::printf("user,date,level,rhr,n,base_mean,base_sd\n");
  Baseline b{};
  while (std::getline(std::cin, line)) {
    std::stringstream ss(line);
    std::string rhr, n, steps;
    std::getline(ss, user, ',');
    std::getline(ss, date, ',');
    std::getline(ss, rhr, ',');
    std::getline(ss, n, ',');
    std::getline(ss, steps, ',');
    if (user != cur) b = Baseline{}, cur = user;
    DayStats d{};
    d.n = std::stoi(n) > UINT16_MAX ? UINT16_MAX : std::stoi(n);
    d.hrSum = std::stod(rhr) * d.n;
    if (useSteps) d.nT = d.n, d.tSum = -std::stod(steps) / 1000 * d.n;
    float mean = b.hrMean, sd = std::fmax(hrSd(b), HR_SD_FLOOR);  // baseline the day was judged against
    Level lv;
    if (!endOfDay(b, d, lv)) continue;  // < MIN_SAMPLES_PER_DAY resting minutes: day skipped, like the device
    std::printf("%s,%s,%s,%s,%d,%.2f,%.2f\n", user.c_str(), date.c_str(), levelName(lv), rhr.c_str(), d.n, mean, sd);
  }
}
