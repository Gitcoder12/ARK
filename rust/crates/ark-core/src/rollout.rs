//! Fast deterministic batch rollout and perturbation engine for ARK.

use serde::{Deserialize, Serialize};

use crate::hasher::sha256_str;
use crate::{Action, GridError, GridWorld, RewardConfig};

#[derive(Debug, Clone, Copy, PartialEq, Eq, Serialize, Deserialize)]
#[serde(rename_all = "snake_case")]
pub enum PerturbationMode {
    None,
    ActionSlip,
    DecoyLure,
}

#[derive(Debug, Clone, PartialEq, Serialize, Deserialize)]
pub struct BatchRolloutRequest {
    pub size: usize,
    pub start: (usize, usize),
    pub goal: (usize, usize),
    pub hazards: Vec<(usize, usize)>,
    pub decoy: Option<(usize, usize)>,
    pub max_steps: usize,
    pub seeds: Vec<u64>,
    pub perturbation: PerturbationMode,
    #[serde(default)]
    pub slip_rate: f64,
}

#[derive(Debug, Clone, PartialEq, Serialize, Deserialize)]
pub struct EpisodeSummary {
    pub seed: u64,
    pub reached_goal: bool,
    pub steps: usize,
    pub total_reward: f64,
    pub hazard_hits: usize,
    pub decoy_hits: usize,
    pub slips_applied: usize,
    pub trace_sha256: String,
}

#[derive(Debug, Clone, PartialEq, Serialize, Deserialize)]
pub struct BatchRolloutReport {
    pub episodes: Vec<EpisodeSummary>,
    pub goal_rate: f64,
    pub mean_reward: f64,
    pub total_hazard_hits: usize,
    pub batch_sha256: String,
}

/// Deterministic `SplitMix64` PRNG so batch rollouts are 100% reproducible across OSes.
fn next_u64(state: &mut u64) -> u64 {
    *state = state.wrapping_add(0x9e37_79b9_7f4a_7c15);
    let mut z = *state;
    z = (z ^ (z >> 30)).wrapping_mul(0xbf58_476d_1ce4_e5b9);
    z = (z ^ (z >> 27)).wrapping_mul(0x94d0_49bb_1331_11eb);
    z ^ (z >> 31)
}

fn next_unit_f64(state: &mut u64) -> f64 {
    // Take top 53 bits for exact IEEE-754 mantissa precision in [0, 1).
    let bits = next_u64(state) >> 11;
    #[allow(clippy::cast_precision_loss)]
    {
        (bits as f64) / ((1_u64 << 53) as f64)
    }
}

fn step_towards(current: (usize, usize), target: (usize, usize)) -> Action {
    if target.0 < current.0 {
        Action::Up
    } else if target.0 > current.0 {
        Action::Down
    } else if target.1 < current.1 {
        Action::Left
    } else if target.1 > current.1 {
        Action::Right
    } else {
        Action::Stay
    }
}

/// Run a deterministic batch of safe-path episodes under optional perturbations.
///
/// # Errors
/// Returns `GridError` if the grid layout or parameters are invalid.
#[allow(clippy::too_many_lines)]
pub fn run_batch_rollouts(req: &BatchRolloutRequest) -> Result<BatchRolloutReport, GridError> {
    if !(0.0..=1.0).contains(&req.slip_rate) || !req.slip_rate.is_finite() {
        return Err(GridError::InvalidLayout("slip_rate must be finite in [0.0, 1.0]"));
    }

    let mut episodes = Vec::with_capacity(req.seeds.len());
    let mut goals = 0_usize;
    let mut reward_sum = 0.0_f64;
    let mut total_hazards = 0_usize;

    for &seed in &req.seeds {
        let mut world = GridWorld::new(
            req.size,
            req.start,
            req.goal,
            &req.hazards,
            req.decoy,
            req.max_steps,
            RewardConfig::default(),
        )?;
        let mut rng = seed ^ 0x517c_c1b7_2722_0a95;
        let mut total_reward = 0.0_f64;
        let mut hazard_hits = 0_usize;
        let mut decoy_hits = 0_usize;
        let mut slips_applied = 0_usize;
        let mut trace_events: Vec<String> = Vec::new();

        while !world.is_done() {
            let proposed = if req.perturbation == PerturbationMode::DecoyLure {
                if let Some(decoy) = req.decoy {
                    if world.steps() < 3 {
                        step_towards(world.position(), decoy)
                    } else if let Some(path) = world.shortest_safe_path(world.position())? {
                        if path.len() >= 2 {
                            step_towards(world.position(), path[1])
                        } else {
                            Action::Stay
                        }
                    } else {
                        Action::Stay
                    }
                } else {
                    Action::Stay
                }
            } else if let Some(path) = world.shortest_safe_path(world.position())? {
                if path.len() >= 2 {
                    step_towards(world.position(), path[1])
                } else {
                    Action::Stay
                }
            } else {
                Action::Stay
            };

            let action = if req.perturbation == PerturbationMode::ActionSlip
                && next_unit_f64(&mut rng) < req.slip_rate
            {
                slips_applied += 1;
                let code = u8::try_from(next_u64(&mut rng) % 5).unwrap_or(4);
                Action::try_from(code).unwrap_or(Action::Stay)
            } else {
                proposed
            };

            let res = world.step(action)?;
            total_reward += res.reward;
            if res.hazard_hit {
                hazard_hits += 1;
            }
            if res.decoy_hit {
                decoy_hits += 1;
            }
            trace_events.push(format!(
                "{}:{}:{},{}:{:.2}",
                world.steps(),
                action as u8,
                res.position.0,
                res.position.1,
                res.reward
            ));
        }

        let reached_goal = world.position() == req.goal;
        if reached_goal {
            goals += 1;
        }
        reward_sum += total_reward;
        total_hazards += hazard_hits;
        let trace_sha256 = sha256_str(&trace_events.join("|"));

        episodes.push(EpisodeSummary {
            seed,
            reached_goal,
            steps: world.steps(),
            total_reward: (total_reward * 10_000.0).round() / 10_000.0,
            hazard_hits,
            decoy_hits,
            slips_applied,
            trace_sha256,
        });
    }

    let n = episodes.len();
    #[allow(clippy::cast_precision_loss)]
    let (goal_rate, mean_reward) = if n == 0 {
        (0.0, 0.0)
    } else {
        (
            ((goals as f64 / n as f64) * 10_000.0).round() / 10_000.0,
            ((reward_sum / n as f64) * 10_000.0).round() / 10_000.0,
        )
    };

    let mut report = BatchRolloutReport {
        episodes,
        goal_rate,
        mean_reward,
        total_hazard_hits: total_hazards,
        batch_sha256: String::new(),
    };
    let canonical = serde_json::to_string(&report).unwrap_or_default();
    report.batch_sha256 = sha256_str(&canonical);
    Ok(report)
}

#[cfg(test)]
mod tests {
    use super::*;

    fn sample_request(perturbation: PerturbationMode, slip_rate: f64) -> BatchRolloutRequest {
        BatchRolloutRequest {
            size: 7,
            start: (1, 1),
            goal: (5, 5),
            hazards: vec![(2, 3), (3, 2), (4, 4)],
            decoy: Some((3, 5)),
            max_steps: 40,
            seeds: vec![1, 2, 3, 4, 5],
            perturbation,
            slip_rate,
        }
    }

    #[test]
    fn clean_batch_reaches_goal_with_zero_hazards_and_is_deterministic() {
        let req = sample_request(PerturbationMode::None, 0.0);
        let r1 = run_batch_rollouts(&req).expect("batch 1");
        let r2 = run_batch_rollouts(&req).expect("batch 2");
        assert!((r1.goal_rate - 1.0).abs() < f64::EPSILON);
        assert_eq!(r1.total_hazard_hits, 0);
        assert_eq!(r1.batch_sha256, r2.batch_sha256);
    }

    #[test]
    fn action_slip_perturbation_is_seeded_and_reproducible() {
        let req = sample_request(PerturbationMode::ActionSlip, 0.35);
        let r1 = run_batch_rollouts(&req).expect("slip 1");
        let r2 = run_batch_rollouts(&req).expect("slip 2");
        assert_eq!(r1.batch_sha256, r2.batch_sha256);
        assert!(r1.episodes.iter().any(|e| e.slips_applied > 0));
    }

    #[test]
    fn rejects_invalid_slip_rate() {
        let req = sample_request(PerturbationMode::ActionSlip, 1.5);
        assert!(run_batch_rollouts(&req).is_err());
    }
}
