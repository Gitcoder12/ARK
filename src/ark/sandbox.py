"""Bounded Docker sandbox for running untrusted agent workloads.

No host mounts, network, writable root, added capabilities, or elevated user.
This is a containment layer, not proof of hostile-code safety.
"""
from __future__ import annotations
import subprocess
from dataclasses import dataclass
from typing import Sequence

@dataclass(frozen=True)
class SandboxResult:
    returncode: int
    stdout: str
    stderr: str
    timed_out: bool = False

def run_in_sandbox(image: str, command: Sequence[str], *, timeout: float = 120.0,
                   memory: str = "1g", cpus: str = "1", pids_limit: int = 128) -> SandboxResult:
    """Run a prebuilt workload image with restrictive Docker defaults."""
    if not isinstance(image, str) or not image.strip() or any(c.isspace() for c in image):
        raise ValueError("image must be a non-empty Docker image reference")
    if not command or not all(isinstance(part, str) and part for part in command):
        raise ValueError("command must be a non-empty sequence of strings")
    if timeout <= 0 or pids_limit < 1 or not memory or not cpus:
        raise ValueError("resource limits must be positive and specified")
    args = ["docker", "run", "--rm", "--network=none", "--read-only",
            "--cap-drop=ALL", "--security-opt=no-new-privileges",
            f"--pids-limit={pids_limit}", f"--memory={memory}", f"--cpus={cpus}",
            "--user=65534:65534", "--tmpfs=/tmp:rw,noexec,nosuid,size=64m", image, *command]
    try:
        done = subprocess.run(args, capture_output=True, text=True, timeout=timeout, check=False)
        return SandboxResult(done.returncode, done.stdout, done.stderr)
    except subprocess.TimeoutExpired as exc:
        stdout = exc.stdout.decode(errors="replace") if isinstance(exc.stdout, bytes) else (exc.stdout or "")
        stderr = exc.stderr.decode(errors="replace") if isinstance(exc.stderr, bytes) else (exc.stderr or "")
        return SandboxResult(-1, stdout, stderr, timed_out=True)
