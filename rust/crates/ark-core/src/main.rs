//! Compiled JSON CLI bridge for `ark-core`.

use ark_core::ability::{evaluate_fleet_gate, FleetGateRequest};
use ark_core::hasher::{sha256_str, verify_chain, AuditEvent};
use ark_core::policy::{evaluate_policy, PolicyRequest};
use ark_core::rollout::{run_batch_rollouts, BatchRolloutRequest};
use std::env;
use std::io::{self, Read};
use std::process::ExitCode;

fn read_stdin() -> Result<String, String> {
    let mut buf = String::new();
    io::stdin()
        .read_to_string(&mut buf)
        .map_err(|e| format!("failed reading stdin: {e}"))?;
    Ok(buf)
}

fn main() -> ExitCode {
    let args: Vec<String> = env::args().collect();
    if args.len() < 2 {
        eprintln!(
            "Usage:\n  ark-core simulate < stdin.json\n  ark-core check-policy < stdin.json\n  ark-core fleet-gate < stdin.json\n  ark-core verify-chain < stdin.json\n  ark-core sha256 <text>"
        );
        return ExitCode::from(2);
    }

    match args[1].as_str() {
        "simulate" => {
            let Ok(raw) = read_stdin() else {
                return ExitCode::FAILURE;
            };
            let req: BatchRolloutRequest = match serde_json::from_str(&raw) {
                Ok(r) => r,
                Err(e) => {
                    eprintln!("invalid simulate JSON: {e}");
                    return ExitCode::from(2);
                }
            };
            match run_batch_rollouts(&req) {
                Ok(report) => {
                    println!(
                        "{}",
                        serde_json::to_string(&report).unwrap_or_else(|_| "{}".to_string())
                    );
                    ExitCode::SUCCESS
                }
                Err(e) => {
                    eprintln!("simulation error: {e:?}");
                    ExitCode::FAILURE
                }
            }
        }
        "check-policy" => {
            let Ok(raw) = read_stdin() else {
                return ExitCode::FAILURE;
            };
            let req: PolicyRequest = match serde_json::from_str(&raw) {
                Ok(r) => r,
                Err(e) => {
                    eprintln!("invalid policy JSON: {e}");
                    return ExitCode::from(2);
                }
            };
            let verdict = evaluate_policy(&req);
            println!(
                "{}",
                serde_json::to_string(&verdict).unwrap_or_else(|_| "{}".to_string())
            );
            ExitCode::SUCCESS
        }
        "fleet-gate" => {
            let Ok(raw) = read_stdin() else {
                return ExitCode::FAILURE;
            };
            let req: FleetGateRequest = match serde_json::from_str(&raw) {
                Ok(r) => r,
                Err(e) => {
                    eprintln!("invalid fleet-gate JSON: {e}");
                    return ExitCode::from(2);
                }
            };
            let verdict = evaluate_fleet_gate(&req);
            println!(
                "{}",
                serde_json::to_string(&verdict).unwrap_or_else(|_| "{}".to_string())
            );
            ExitCode::SUCCESS
        }
        "verify-chain" => {
            let Ok(raw) = read_stdin() else {
                return ExitCode::FAILURE;
            };
            let chain: Vec<AuditEvent> = match serde_json::from_str(&raw) {
                Ok(c) => c,
                Err(e) => {
                    eprintln!("invalid chain JSON: {e}");
                    return ExitCode::from(2);
                }
            };
            let valid = verify_chain(&chain);
            println!("{}", serde_json::json!({ "valid": valid, "count": chain.len() }));
            ExitCode::SUCCESS
        }
        "sha256" => {
            let text = args.get(2).map_or("", String::as_str);
            println!("{}", serde_json::json!({ "sha256": sha256_str(text) }));
            ExitCode::SUCCESS
        }
        other => {
            eprintln!("unknown subcommand: {other}");
            ExitCode::from(2)
        }
    }
}
