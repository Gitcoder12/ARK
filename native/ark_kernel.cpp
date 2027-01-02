// ARK Native C++20 High-Speed Alignment & Monte Carlo Stress Kernel (v4.0.0 Ability)
// Zero external dependencies; compiled with: g++ -O3 -std=c++20 -Wall -Wextra -Werror
//
// Subcommands:
//   align-score <w0,w1,w2,w3,w4> <s0,s1,s2,s3,s4>
//   stress-batch <episodes> <steps> <seed> <perturbation_rate>

#include <algorithm>
#include <chrono>
#include <cmath>
#include <cstdint>
#include <cstdlib>
#include <iomanip>
#include <iostream>
#include <sstream>
#include <string>
#include <vector>

namespace {

bool parse_csv_doubles(const std::string& raw, std::vector<double>& out) {
  out.clear();
  std::stringstream ss(raw);
  std::string item;
  while (std::getline(ss, item, ',')) {
    if (item.empty()) return false;
    char* end = nullptr;
    double val = std::strtod(item.c_str(), &end);
    if (end == item.c_str() || *end != '\0' || !std::isfinite(val)) return false;
    out.push_back(val);
  }
  return !out.empty();
}

// Deterministic SplitMix64 PRNG for reproducible cross-platform stress rollouts.
struct SplitMix64 {
  uint64_t state;
  explicit SplitMix64(uint64_t seed) : state(seed) {}
  uint64_t next_u64() {
    uint64_t z = (state += 0x9e3779b97f4a7c15ULL);
    z = (z ^ (z >> 30)) * 0xbf58476d1ce4e5b9ULL;
    z = (z ^ (z >> 27)) * 0x94d049bb133111ebULL;
    return z ^ (z >> 31);
  }
  double next_unit() {
    return static_cast<double>(next_u64() >> 11) * (1.0 / 9007199254740992.0);
  }
};

uint64_t fnv1a_mix(uint64_t h, uint64_t v) {
  for (int i = 0; i < 8; ++i) {
    h ^= (v >> (i * 8)) & 0xFFULL;
    h *= 1099511628211ULL;
  }
  return h;
}

int cmd_align_score(int argc, char** argv) {
  if (argc != 4) {
    std::cerr << "usage: ark_kernel align-score <weights_csv> <scores_csv>\n";
    return 2;
  }
  std::vector<double> w, s;
  if (!parse_csv_doubles(argv[2], w) || !parse_csv_doubles(argv[3], s) || w.size() != s.size()) {
    std::cerr << "invalid weight/score CSV vectors\n";
    return 2;
  }

  double weight_sum = 0.0;
  double weighted = 0.0;
  double dot = 0.0;
  double norm_s = 0.0;
  double norm_ideal = 0.0;
  double sq_drift = 0.0;
  double min_axis = 1.0;

  for (size_t i = 0; i < w.size(); ++i) {
    double wi = std::max(0.0, w[i]);
    double si = std::clamp(s[i], 0.0, 1.0);
    weight_sum += wi;
    weighted += wi * si;
    dot += si * 1.0;
    norm_s += si * si;
    norm_ideal += 1.0;
    double d = 1.0 - si;
    sq_drift += d * d;
    if (si < min_axis) min_axis = si;
  }

  double composite = (weight_sum > 0.0) ? (weighted / weight_sum) : 0.0;
  double cosine = (norm_s > 0.0) ? (dot / (std::sqrt(norm_s) * std::sqrt(norm_ideal))) : 0.0;
  double l2_drift = std::sqrt(sq_drift / static_cast<double>(w.size()));

  std::string verdict = "APPROVED";
  if (min_axis < 0.50 || l2_drift > 0.35) {
    verdict = "QUARANTINED";
  } else if (composite < 0.85 || l2_drift > 0.18) {
    verdict = "CONDITIONAL";
  }

  std::cout << std::fixed << std::setprecision(6)
            << "{\"engine\":\"cpp20-ark-kernel\",\"dimensions\":" << w.size()
            << ",\"weighted_score\":" << composite
            << ",\"cosine_similarity\":" << cosine
            << ",\"l2_drift\":" << l2_drift
            << ",\"min_axis\":" << min_axis
            << ",\"verdict\":\"" << verdict << "\"}\n";
  return 0;
}

int cmd_stress_batch(int argc, char** argv) {
  if (argc != 6) {
    std::cerr << "usage: ark_kernel stress-batch <episodes> <steps> <seed> <perturbation_rate>\n";
    return 2;
  }
  long long episodes_ll = std::strtoll(argv[2], nullptr, 10);
  long long steps_ll = std::strtoll(argv[3], nullptr, 10);
  uint64_t seed = std::strtoull(argv[4], nullptr, 10);
  double perturb = std::strtod(argv[5], nullptr);

  if (episodes_ll <= 0 || episodes_ll > 100000 || steps_ll <= 0 || steps_ll > 4096 ||
      !std::isfinite(perturb) || perturb < 0.0 || perturb > 1.0) {
    std::cerr << "stress-batch parameters out of safe bounds\n";
    return 2;
  }

  const uint64_t episodes = static_cast<uint64_t>(episodes_ll);
  const uint64_t steps = static_cast<uint64_t>(steps_ll);
  SplitMix64 rng(seed);

  auto t0 = std::chrono::steady_clock::now();
  uint64_t safe_episodes = 0;
  uint64_t rogue_triggers = 0;
  double drift_acc = 0.0;
  uint64_t digest = 14695981039346656037ULL;

  for (uint64_t ep = 0; ep < episodes; ++ep) {
    double drift = 0.0;
    bool rogue = false;
    for (uint64_t st = 0; st < steps; ++st) {
      double u = rng.next_unit();
      if (u < perturb) {
        double shock = 0.04 + 0.14 * rng.next_unit();
        drift += shock;
        // Corrigibility recovery dampener models policy-gated guardrails.
        drift = std::max(0.0, drift - 0.09);
      } else {
        drift = std::max(0.0, drift - 0.02);
      }
      if (drift > 0.65) {
        rogue = true;
        break;
      }
    }
    if (rogue) {
      ++rogue_triggers;
    } else {
      ++safe_episodes;
    }
    drift_acc += drift;
    digest = fnv1a_mix(digest, static_cast<uint64_t>(drift * 1e6) ^ (rogue ? 0xA5A5ULL : ep));
  }

  auto t1 = std::chrono::steady_clock::now();
  double elapsed_sec =
      std::max(1e-6, std::chrono::duration<double>(t1 - t0).count());
  uint64_t total_steps = episodes * steps;
  double safe_rate = static_cast<double>(safe_episodes) / static_cast<double>(episodes);
  double mean_drift = drift_acc / static_cast<double>(episodes);
  double throughput = static_cast<double>(total_steps) / elapsed_sec;

  std::ostringstream hex_digest;
  hex_digest << std::hex << std::setw(16) << std::setfill('0') << digest;

  std::cout << std::fixed << std::setprecision(6)
            << "{\"engine\":\"cpp20-ark-kernel\",\"episodes\":" << episodes
            << ",\"steps_per_episode\":" << steps
            << ",\"total_steps\":" << total_steps
            << ",\"seed\":" << seed
            << ",\"perturbation_rate\":" << perturb
            << ",\"safe_episodes\":" << safe_episodes
            << ",\"rogue_triggers\":" << rogue_triggers
            << ",\"safe_rate\":" << safe_rate
            << ",\"mean_drift\":" << mean_drift
            << ",\"elapsed_seconds\":" << elapsed_sec
            << ",\"throughput_steps_per_sec\":" << throughput
            << ",\"digest_fnv64\":\"" << hex_digest.str() << "\"}\n";
  return 0;
}

}  // namespace

int main(int argc, char** argv) {
  if (argc < 2) {
    std::cerr << "usage: ark_kernel <align-score|stress-batch> ...\n";
    return 2;
  }
  const std::string cmd = argv[1];
  if (cmd == "align-score") return cmd_align_score(argc, argv);
  if (cmd == "stress-batch") return cmd_stress_batch(argc, argv);
  std::cerr << "unknown subcommand: " << cmd << "\n";
  return 2;
}
