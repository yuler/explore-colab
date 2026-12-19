"""GPU allocation pacing + logging for MiniMax H3 (sibling of run_job.py)."""

from __future__ import annotations

import datetime as dt
import json
import os
import subprocess
import time
from pathlib import Path
from typing import Any, Callable

from term import bold, cyan, dim, green, tag, yellow

# MiniMax H3 needs CC >= 8.0 (L4/A100/G4/H100). T4 is never useful here.
H3_SUPPORTED_GPUS = frozenset({"L4", "A100", "G4", "H100"})
DEFAULT_GPU_SPEC = "L4,A100,G4"
# One shot per `colab new`; we pace retries ourselves (default CLI is 3×10/20/40s).
ALLOC_CLI_RETRIES = "0"
DEFAULT_ALLOC_INTERVAL_SEC = 45.0
DEFAULT_ALLOC_ROUNDS = 4

ProgressWriter = Callable[..., None]


def parse_gpu_candidates(spec: str) -> list[str]:
    raw = [g.strip().upper() for g in str(spec).split(",") if g.strip()]
    kept: list[str] = []
    skipped: list[str] = []
    for g in raw:
        if g in H3_SUPPORTED_GPUS:
            if g not in kept:
                kept.append(g)
        else:
            skipped.append(g)
    if skipped:
        print(
            f"{tag('gpu', 'gpu')} Skipping unsupported for H3: "
            f"{yellow(', '.join(skipped))} (need L4/A100/G4/H100)",
            flush=True,
        )
    if not kept:
        raise ValueError(
            f"No H3-capable GPUs in spec {spec!r}. Supported: {', '.join(sorted(H3_SUPPORTED_GPUS))}"
        )
    return kept


def allocate_session(
    *,
    colab_bin: str,
    session: str,
    candidates: list[str],
    out_dir: Path,
    rounds: int,
    interval_sec: float,
    write_progress: ProgressWriter,
) -> tuple[str, list[dict[str, Any]]]:
    """Try GPUs round-robin with pacing; write allocate.json + allocate_log.jsonl."""
    log_path = out_dir / "allocate_log.jsonl"
    state_path = out_dir / "allocate.json"
    attempts: list[dict[str, Any]] = []
    total_planned = rounds * len(candidates)
    attempt_n = 0
    env = os.environ.copy()
    env["COLAB_CLI_ASSIGN_RETRIES"] = ALLOC_CLI_RETRIES

    def persist(status: str, current: dict[str, Any] | None = None) -> None:
        payload = {
            "status": status,
            "attempt": attempt_n,
            "total_planned": total_planned,
            "rounds": rounds,
            "interval_sec": interval_sec,
            "candidates": candidates,
            "current": current,
            "attempts": attempts,
            "updated_at": dt.datetime.now().isoformat(timespec="seconds"),
        }
        state_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
        write_progress(
            "allocate",
            status="running" if status == "running" else status,
            allocate={
                "attempt": attempt_n,
                "total_planned": total_planned,
                "gpu": None if current is None else current.get("gpu"),
                "round": None if current is None else current.get("round"),
                "result": None if current is None else current.get("result"),
            },
        )

    for round_i in range(1, rounds + 1):
        for cand in candidates:
            attempt_n += 1
            started = dt.datetime.now().isoformat(timespec="seconds")
            t0 = time.time()
            current = {
                "attempt": attempt_n,
                "round": round_i,
                "gpu": cand,
                "started_at": started,
                "result": "requesting",
            }
            print(
                f"{tag('alloc', 'alloc')} #{bold(str(attempt_n))}/{total_planned} "
                f"round {round_i}/{rounds} → requesting {cyan(bold(cand))}",
                flush=True,
            )
            persist("running", current)

            cmd = [colab_bin, "new", "-s", session, "--gpu", cand]
            print(f"{tag('$', 'cmd')} {dim(' '.join(cmd))}", flush=True)
            try:
                subprocess.run(cmd, check=True, text=True, env=env)
                elapsed = round(time.time() - t0, 1)
                entry = {
                    **current,
                    "result": "ok",
                    "elapsed_sec": elapsed,
                    "ended_at": dt.datetime.now().isoformat(timespec="seconds"),
                }
                attempts.append(entry)
                with log_path.open("a", encoding="utf-8") as fh:
                    fh.write(json.dumps(entry, ensure_ascii=False) + "\n")
                persist("ok", entry)
                print(
                    f"{tag('alloc', 'ok')} Got {green(bold(cand))} on attempt #{attempt_n}",
                    flush=True,
                )
                return cand, attempts
            except subprocess.CalledProcessError as exc:
                elapsed = round(time.time() - t0, 1)
                entry = {
                    **current,
                    "result": "fail",
                    "exit_code": exc.returncode,
                    "elapsed_sec": elapsed,
                    "ended_at": dt.datetime.now().isoformat(timespec="seconds"),
                }
                attempts.append(entry)
                with log_path.open("a", encoding="utf-8") as fh:
                    fh.write(json.dumps(entry, ensure_ascii=False) + "\n")
                persist("running", entry)
                print(
                    f"{tag('alloc', 'warn')} #{attempt_n} {yellow(cand)} failed "
                    f"(exit {exc.returncode}) in {elapsed}s",
                    flush=True,
                )

            if attempt_n < total_planned and interval_sec > 0:
                print(
                    f"{tag('alloc', 'alloc')} Waiting {dim(f'{interval_sec:.0f}s')} before next try...",
                    flush=True,
                )
                time.sleep(interval_sec)

    persist("exhausted", attempts[-1] if attempts else None)
    raise RuntimeError(
        f"Failed to allocate any of {candidates} after {attempt_n} attempts "
        f"({rounds} rounds, interval {interval_sec:.0f}s)."
    )
