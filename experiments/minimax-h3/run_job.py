#!/usr/bin/env python3
"""Local Colab CLI adapter/runner for MiniMax H3 batch jobs.

Contract:
  Input:  job.json (+ optional local reference images)
  Output: outputs/minimax-h3/<run_id>/{<shot_id>.mp4, metrics.json}

Guarantees:
  - Records `colab usage` before and after
  - Allocates the requested GPU session (`colab new -s <name> --gpu L4`)
  - Always tears down the session in `finally` (`colab stop -s <name>`)
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import re
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from typing import Any

HERE = Path(__file__).resolve().parent
REPO_ROOT = HERE.parent.parent
REMOTE_WORKER = HERE / "remote_worker.py"
REMOTE_JOB_DIR = "/content/h3_job"


def run_cmd(cmd: list[str], *, check: bool = True, capture: bool = False) -> subprocess.CompletedProcess[str]:
    print(f"$ {' '.join(cmd)}", flush=True)
    return subprocess.run(
        cmd,
        text=True,
        capture_output=capture,
        check=check,
    )


def get_usage(retries: int = 3) -> dict[str, Any]:
    last_err: Exception | None = None
    for attempt in range(1, retries + 1):
        try:
            proc = run_cmd(["colab", "usage"], capture=True)
            text = proc.stdout.strip()
            def extract(pat: str) -> float | None:
                m = re.search(pat, text)
                return float(m.group(1)) if m else None
            return {
                "balance": extract(r"balance:\s*([\d.]+)"),
                "rate_per_hour": extract(r"rate:\s*([\d.]+)"),
                "active_assignments": int(extract(r"assignments:\s*(\d+)") or 0),
                "raw": text,
            }
        except subprocess.CalledProcessError as exc:
            last_err = exc
            if attempt < retries:
                print(f"[warn] colab usage failed (attempt {attempt}/{retries}), retrying...", flush=True)
                time.sleep(2)
    raise last_err  # type: ignore[misc]


def prepare_remote_job(job_path: Path) -> tuple[dict[str, Any], list[tuple[Path, str]]]:
    job = json.loads(job_path.read_text(encoding="utf-8"))
    uploads: list[tuple[Path, str]] = []
    job_base = job_path.parent

    for shot in job.get("shots", []):
        if shot.get("mode", "t2v").lower() == "i2v":
            ref_rel = shot.get("ref_image")
            if not ref_rel:
                raise ValueError(f"Shot '{shot['id']}' has mode=i2v but no 'ref_image'.")
            ref_local = (job_base / ref_rel).resolve()
            if not ref_local.is_file():
                raise FileNotFoundError(f"Reference image not found: {ref_local}")
            remote_name = f"{shot['id']}_{ref_local.name}"
            shot["remote_ref_name"] = remote_name
            uploads.append((ref_local, f"{REMOTE_JOB_DIR}/refs/{remote_name}"))

    return job, uploads


def main() -> None:
    parser = argparse.ArgumentParser(description="Run a MiniMax H3 job.json batch on Google Colab.")
    parser.add_argument("job", type=Path, help="Path to job.json")
    parser.add_argument("--out-dir", type=Path, default=None, help="Override local output directory")
    parser.add_argument("--reuse-session", action="store_true", help="Reuse an already-allocated session instead of calling colab new")
    parser.add_argument("--keep-session", action="store_true", help="Do not stop Colab session on exit (for debugging)")
    args = parser.parse_args()

    job_path = args.job.resolve()
    job, ref_uploads = prepare_remote_job(job_path)

    gpu = job.get("gpu", "L4")
    session = job.get("session", "h3-batch")
    run_id = dt.datetime.now().strftime("%Y%m%d-%H%M%S")
    out_dir = (args.out_dir or (REPO_ROOT / "outputs" / "minimax-h3" / run_id)).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)

    usage_before = get_usage()
    print(f"[colab] Balance before: {usage_before['balance']} CU", flush=True)

    t_start = time.time()
    allocated = False
    remote_metrics: dict[str, Any] = {}
    error_msg: str | None = None

    try:
        if not args.reuse_session:
            run_cmd(["colab", "new", "-s", session, "--gpu", gpu])
        allocated = True

        # Ensure remote directories exist before uploading
        prep_py = f"import pathlib; pathlib.Path('{REMOTE_JOB_DIR}/refs').mkdir(parents=True, exist_ok=True)"
        subprocess.run(["colab", "exec", "-s", session], input=prep_py, text=True, check=True)

        with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False, encoding="utf-8") as tmp:
            json.dump(job, tmp, ensure_ascii=False, indent=2)
            tmp_job_path = Path(tmp.name)

        try:
            run_cmd(["colab", "upload", "-s", session, str(tmp_job_path), f"{REMOTE_JOB_DIR}/job.json"])
        finally:
            tmp_job_path.unlink(missing_ok=True)

        for local_ref, remote_ref in ref_uploads:
            run_cmd(["colab", "upload", "-s", session, str(local_ref), remote_ref])

        # Phase 1: Setup ComfyUI + download weights + start server
        run_cmd(["colab", "exec", "-s", session, "--timeout", "1800", "--env", "H3_ACTION=setup", "-f", str(REMOTE_WORKER)])

        # Phase 2: Render one shot per exec call and download MP4 immediately
        for shot in job.get("shots", []):
            shot_id = shot["id"]
            run_cmd([
                "colab", "exec", "-s", session,
                "--timeout", "1800",
                "--env", "H3_ACTION=render",
                "--env", f"H3_SHOT_ID={shot_id}",
                "-f", str(REMOTE_WORKER),
            ])
            fname = f"{shot_id}.mp4"
            run_cmd(["colab", "download", "-s", session, f"{REMOTE_JOB_DIR}/out/{fname}", str(out_dir / fname)])

        local_remote_metrics = out_dir / "remote_metrics.json"
        run_cmd(["colab", "download", "-s", session, f"{REMOTE_JOB_DIR}/remote_metrics.json", str(local_remote_metrics)])
        remote_metrics = json.loads(local_remote_metrics.read_text(encoding="utf-8"))

    except Exception as exc:
        error_msg = f"{type(exc).__name__}: {exc}"
        print(f"[error] {error_msg}", file=sys.stderr, flush=True)
    finally:
        if allocated and not args.keep_session:
            print(f"[colab] Stopping session '{session}' to stop CU billing...", flush=True)
            run_cmd(["colab", "stop", "-s", session], check=False)

    wall_sec = round(time.time() - t_start, 1)
    usage_after = get_usage()
    cu_delta = None
    if usage_before["balance"] is not None and usage_after["balance"] is not None:
        cu_delta = round(usage_before["balance"] - usage_after["balance"], 4)

    summary = {
        "run_id": run_id,
        "job_file": str(job_path),
        "gpu_requested": gpu,
        "wall_sec": wall_sec,
        "cu_before": usage_before["balance"],
        "cu_after": usage_after["balance"],
        "cu_used": cu_delta,
        "active_assignments_after": usage_after["active_assignments"],
        "error": error_msg,
        "remote": remote_metrics,
    }
    summary_path = out_dir / "metrics.json"
    summary_path.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")

    print("\n" + "=" * 60)
    print(f"Output dir : {out_dir}")
    print(f"Wall time  : {wall_sec}s")
    print(f"CU before  : {usage_before['balance']}  ->  after: {usage_after['balance']}  (used: {cu_delta})")
    print(f"Active VMs : {usage_after['active_assignments']}")
    print("=" * 60)

    if error_msg:
        sys.exit(1)


if __name__ == "__main__":
    main()
