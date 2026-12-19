#!/usr/bin/env python3
"""Local Colab CLI adapter/runner for MiniMax H3 batch jobs.

Contract:
  Input:  job.json (+ optional local reference images)
  Output: outputs/minimax-h3/<run_id>/{<shot_id>.mp4, metrics.json}

Guarantees:
  - Records `colab usage` before and after
  - Allocates GPU with paced fallback (L4/A100/G4/H100; T4 stripped), logs to allocate.json
  - Always tears down the session in `finally` (`colab stop -s <name>`)
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import os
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
_MISE_COLAB = Path.home() / ".local/share/mise/installs/pipx-google-colab-cli/latest/bin/colab"
COLAB_BIN = str(_MISE_COLAB) if _MISE_COLAB.is_file() else "colab"

# GPU allocate pacing + T4 filter: see allocate.py; colors: see term.py
sys.path.insert(0, str(HERE))
from allocate import (  # noqa: E402
    ALLOC_CLI_RETRIES,
    DEFAULT_ALLOC_INTERVAL_SEC,
    DEFAULT_ALLOC_ROUNDS,
    DEFAULT_GPU_SPEC,
    allocate_session,
    parse_gpu_candidates,
)
from term import bold, cyan, dim, green, red, tag, yellow  # noqa: E402


def run_cmd(
    cmd: list[str],
    *,
    check: bool = True,
    capture: bool = False,
    input_text: str | None = None,
    quiet: bool = False,
    timeout: int | None = None,
) -> subprocess.CompletedProcess[str]:
    if cmd and cmd[0] == "colab":
        cmd = [COLAB_BIN, *cmd[1:]]
    if not quiet:
        print(f"{tag('$', 'cmd')} {dim(' '.join(cmd))}", flush=True)
    return subprocess.run(
        cmd,
        input=input_text,
        text=True,
        capture_output=capture,
        check=check,
        timeout=timeout,
    )


def run_cmd_retry(
    cmd: list[str],
    *,
    retries: int = 5,
    base_delay: float = 3.0,
    capture: bool = False,
    input_text: str | None = None,
    quiet: bool = False,
    timeout: int | None = 60,
) -> subprocess.CompletedProcess[str]:
    last_err: Exception | None = None
    for attempt in range(1, retries + 1):
        try:
            return run_cmd(cmd, check=True, capture=capture, input_text=input_text, quiet=quiet, timeout=timeout)
        except (subprocess.CalledProcessError, subprocess.TimeoutExpired) as exc:
            last_err = exc
            if attempt < retries:
                delay = min(base_delay * attempt, 15.0)
                print(
                    f"{tag('warn', 'warn')} command failed (attempt {attempt}/{retries}), "
                    f"retrying in {delay:.0f}s...",
                    flush=True,
                )
                time.sleep(delay)
    raise last_err  # type: ignore[misc]


def run_remote_phase(session: str, action: str, shot_id: str | None = None, poll_sec: int = 15) -> None:
    """Launch remote_worker.py detached on the VM and poll with short resilient exec calls."""
    phase_tag = f"{action}_{shot_id}" if shot_id else action
    log_file = f"{REMOTE_JOB_DIR}/{phase_tag}.log"
    rc_file = f"{REMOTE_JOB_DIR}/{phase_tag}.rc"
    env_parts = [f"H3_ACTION={action}"]
    if shot_id:
        env_parts.append(f"H3_SHOT_ID={shot_id}")
    env_str = " ".join(env_parts)

    launch_py = (
        "import os, pathlib, subprocess\n"
        f"pathlib.Path({rc_file!r}).unlink(missing_ok=True)\n"
        f"pathlib.Path({log_file!r}).write_text('', encoding='utf-8')\n"
        f"cmd = f'PYTHONUNBUFFERED=1 {env_str} python3 {REMOTE_JOB_DIR}/remote_worker.py > {log_file} 2>&1; echo $? > {rc_file}'\n"
        "subprocess.Popen(['bash', '-c', cmd], start_new_session=True)\n"
        "print('LAUNCHED')\n"
    )
    print(f"{tag('phase', 'phase')} Launching detached remote phase: {cyan(phase_tag)}", flush=True)
    run_cmd_retry(["colab", "exec", "-s", session], input_text=launch_py, capture=True, quiet=True)

    offset = 0
    while True:
        time.sleep(poll_sec)
        poll_py = (
            "import json, pathlib\n"
            f"log_p = pathlib.Path({log_file!r})\n"
            f"rc_p = pathlib.Path({rc_file!r})\n"
            "data = log_p.read_bytes() if log_p.exists() else b''\n"
            f"chunk = data[{offset}:].decode('utf-8', errors='replace')\n"
            "rc = int(rc_p.read_text().strip()) if rc_p.exists() and rc_p.read_text().strip() else None\n"
            "print(json.dumps({'offset': len(data), 'chunk': chunk, 'rc': rc}))\n"
        )
        try:
            proc = run_cmd_retry(
                ["colab", "exec", "-s", session],
                input_text=poll_py,
                retries=6,
                base_delay=4.0,
                capture=True,
                quiet=True,
            )
            lines = [ln.strip() for ln in proc.stdout.splitlines() if ln.strip()]
            payload = json.loads(lines[-1])
        except Exception as exc:
            print(f"{tag('warn', 'warn')} poll transient error ({exc}), continuing...", flush=True)
            continue

        chunk = payload.get("chunk", "")
        if chunk:
            print(chunk, end="", flush=True)
        offset = int(payload.get("offset", offset))

        rc = payload.get("rc")
        if rc is not None:
            if rc != 0:
                raise RuntimeError(f"Remote phase '{phase_tag}' exited with status {rc}")
            return


def get_usage(retries: int = 3) -> dict[str, Any]:
    last_err: Exception | None = None
    for attempt in range(1, retries + 1):
        try:
            proc = run_cmd(["colab", "usage"], capture=True, timeout=30)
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
        except (subprocess.CalledProcessError, subprocess.TimeoutExpired) as exc:
            last_err = exc
            if attempt < retries:
                print(
                    f"{tag('warn', 'warn')} colab usage failed (attempt {attempt}/{retries}), retrying...",
                    flush=True,
                )
                time.sleep(2)
    raise last_err  # type: ignore[misc]


def prepare_remote_job(job_path: Path) -> tuple[dict[str, Any], list[tuple[Path, str]]]:
    job = json.loads(job_path.read_text(encoding="utf-8"))
    uploads: list[tuple[Path, str]] = []
    uploaded_remote: set[str] = set()
    job_base = job_path.parent

    def register_ref(ref_rel: str, remote_name: str) -> str:
        ref_local = (job_base / ref_rel).resolve()
        if not ref_local.is_file():
            raise FileNotFoundError(f"Reference image not found: {ref_local}")
        remote_path = f"{REMOTE_JOB_DIR}/refs/{remote_name}"
        if remote_path not in uploaded_remote:
            uploaded_remote.add(remote_path)
            uploads.append((ref_local, remote_path))
        return remote_name

    for shot in job.get("shots", []):
        mode = shot.get("mode", "t2v").lower()
        if mode == "i2v":
            ref_rel = shot.get("ref_image")
            if not ref_rel:
                raise ValueError(f"Shot '{shot['id']}' has mode=i2v but no 'ref_image'.")
            ref_local = (job_base / ref_rel).resolve()
            shot["remote_ref_name"] = register_ref(ref_rel, f"{shot['id']}_{ref_local.name}")
        elif mode == "ref2va":
            ref_rels = shot.get("ref_images", [])
            if not ref_rels:
                raise ValueError(f"Shot '{shot['id']}' has mode=ref2va but no 'ref_images'.")
            remote_names: list[str] = []
            for idx, ref_rel in enumerate(ref_rels):
                ref_local = (job_base / ref_rel).resolve()
                remote_names.append(register_ref(ref_rel, f"shared_{ref_local.name}"))
            shot["remote_ref_names"] = remote_names

    return job, uploads


def main() -> None:
    parser = argparse.ArgumentParser(description="Run a MiniMax H3 job.json batch on Google Colab.")
    parser.add_argument("job", type=Path, help="Path to job.json")
    parser.add_argument("--out-dir", type=Path, default=None, help="Override local output directory")
    parser.add_argument(
        "--gpu",
        type=str,
        default=None,
        help="GPU type or comma-separated fallback list (e.g. A100,L4,G4). T4 is stripped. Overrides H3_GPU / job.json.",
    )
    parser.add_argument(
        "--alloc-interval",
        type=float,
        default=DEFAULT_ALLOC_INTERVAL_SEC,
        help=f"Seconds to wait between GPU allocate attempts (default {DEFAULT_ALLOC_INTERVAL_SEC:.0f})",
    )
    parser.add_argument(
        "--alloc-rounds",
        type=int,
        default=DEFAULT_ALLOC_ROUNDS,
        help=f"How many full passes over the GPU list (default {DEFAULT_ALLOC_ROUNDS})",
    )
    parser.add_argument("--reuse-session", action="store_true", help="Reuse an already-allocated session instead of calling colab new")
    parser.add_argument("--keep-session", action="store_true", help="Do not stop Colab session on exit (for debugging)")
    args = parser.parse_args()

    job_path = args.job.resolve()
    job, ref_uploads = prepare_remote_job(job_path)

    gpu_spec = args.gpu or os.environ.get("H3_GPU") or job.get("gpu") or DEFAULT_GPU_SPEC
    gpu_candidates = parse_gpu_candidates(str(gpu_spec))
    gpu = gpu_candidates[0]
    alloc_attempts: list[dict[str, Any]] = []
    session = job.get("session", "h3-batch")
    run_id = dt.datetime.now().strftime("%Y%m%d-%H%M%S")
    out_dir = (args.out_dir or (REPO_ROOT / "outputs" / "minimax-h3" / run_id)).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)

    usage_before = get_usage()
    print(
        f"{tag('colab', 'colab')} Balance before: {bold(str(usage_before['balance']))} CU",
        flush=True,
    )
    print(
        f"{tag('gpu', 'gpu')} Candidates: {cyan(', '.join(gpu_candidates))} | "
        f"rounds={args.alloc_rounds} interval={args.alloc_interval:.0f}s | "
        f"CLI assign retries={ALLOC_CLI_RETRIES}",
        flush=True,
    )

    t_start = time.time()
    allocated = False
    remote_metrics: dict[str, Any] = {}
    error_msg: str | None = None
    shots = job.get("shots", [])
    completed_shots: list[str] = []
    shot_durations: list[float] = []

    def write_progress(
        phase: str,
        current_shot: str | None = None,
        status: str = "running",
        allocate: dict[str, Any] | None = None,
    ) -> None:
        remaining = max(0, len(shots) - len(completed_shots))
        avg_shot = (sum(shot_durations) / len(shot_durations)) if shot_durations else 175.0
        eta_sec = round(remaining * avg_shot + (180.0 if phase in {"allocate", "setup"} else 0.0), 1)
        payload: dict[str, Any] = {
            "status": status,
            "phase": phase,
            "completed": len(completed_shots),
            "total": len(shots),
            "completed_shots": completed_shots,
            "current_shot": current_shot,
            "elapsed_sec": round(time.time() - t_start, 1),
            "eta_sec": 0.0 if status != "running" else eta_sec,
            "updated_at": dt.datetime.now().isoformat(timespec="seconds"),
        }
        if allocate is not None:
            payload["allocate"] = allocate
        (out_dir / "progress.json").write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")

    write_progress("allocate")

    try:
        if not args.reuse_session:
            gpu, alloc_attempts = allocate_session(
                colab_bin=COLAB_BIN,
                session=session,
                candidates=gpu_candidates,
                out_dir=out_dir,
                rounds=max(1, args.alloc_rounds),
                interval_sec=max(0.0, args.alloc_interval),
                write_progress=write_progress,
            )
        allocated = True

        # Ensure remote directories exist before uploading
        prep_py = f"import pathlib; pathlib.Path('{REMOTE_JOB_DIR}/refs').mkdir(parents=True, exist_ok=True)"
        run_cmd_retry(["colab", "exec", "-s", session], input_text=prep_py, quiet=True)

        with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False, encoding="utf-8") as tmp:
            json.dump(job, tmp, ensure_ascii=False, indent=2)
            tmp_job_path = Path(tmp.name)

        try:
            run_cmd_retry(["colab", "upload", "-s", session, str(tmp_job_path), f"{REMOTE_JOB_DIR}/job.json"])
        finally:
            tmp_job_path.unlink(missing_ok=True)

        run_cmd_retry(["colab", "upload", "-s", session, str(REMOTE_WORKER), f"{REMOTE_JOB_DIR}/remote_worker.py"])

        for local_ref, remote_ref in ref_uploads:
            run_cmd_retry(["colab", "upload", "-s", session, str(local_ref), remote_ref])

        # Phase 1: Setup ComfyUI + download weights + start server (detached + resilient polling)
        write_progress("setup")
        run_remote_phase(session, "setup")

        # Phase 2: Render one shot per detached phase and download MP4 immediately
        for shot in shots:
            shot_id = shot["id"]
            fname = f"{shot_id}.mp4"
            local_clip = out_dir / fname
            if local_clip.is_file() and local_clip.stat().st_size > 0:
                print(
                    f"{tag('resume', 'resume')} Local clip already exists: "
                    f"{yellow(local_clip.name)}, skipping render.",
                    flush=True,
                )
                completed_shots.append(shot_id)
                write_progress("render", current_shot=None)
                continue
            write_progress("render", current_shot=shot_id)
            t_shot = time.time()
            check_py = f"import pathlib; p = pathlib.Path('{REMOTE_JOB_DIR}/out/{fname}'); print('EXISTS' if (p.is_file() and p.stat().st_size > 0) else 'MISSING')"
            check_res = run_cmd_retry(["colab", "exec", "-s", session], input_text=check_py, capture=True, quiet=True, timeout=30)
            if "EXISTS" in check_res.stdout:
                print(
                    f"{tag('resume', 'resume')} Remote clip already rendered: "
                    f"{yellow(fname)}, downloading directly...",
                    flush=True,
                )
            else:
                run_remote_phase(session, "render", shot_id=shot_id)
            run_cmd_retry(["colab", "download", "-s", session, f"{REMOTE_JOB_DIR}/out/{fname}", str(local_clip)], timeout=180)
            completed_shots.append(shot_id)
            shot_durations.append(time.time() - t_shot)
            print(
                f"{tag('ok', 'ok')} Shot {green(shot_id)} done "
                f"({len(completed_shots)}/{len(shots)})",
                flush=True,
            )
            write_progress("render", current_shot=None)

        local_remote_metrics = out_dir / "remote_metrics.json"
        run_cmd_retry(["colab", "download", "-s", session, f"{REMOTE_JOB_DIR}/remote_metrics.json", str(local_remote_metrics)])
        remote_metrics = json.loads(local_remote_metrics.read_text(encoding="utf-8"))
        write_progress("done", status="done")

    except Exception as exc:
        error_msg = f"{type(exc).__name__}: {exc}"
        write_progress("error", status="error")
        print(f"{tag('error', 'error')} {red(error_msg)}", file=sys.stderr, flush=True)
    finally:
        if allocated and not args.keep_session:
            print(
                f"{tag('colab', 'colab')} Stopping session '{session}' to stop CU billing...",
                flush=True,
            )
            try:
                run_cmd_retry(["colab", "stop", "-s", session], retries=5, base_delay=4.0)
            except Exception as stop_exc:
                print(
                    f"{tag('warn', 'warn')} colab stop failed after retries: {stop_exc}",
                    file=sys.stderr,
                    flush=True,
                )

    wall_sec = round(time.time() - t_start, 1)
    usage_after = get_usage()
    cu_delta = None
    if usage_before["balance"] is not None and usage_after["balance"] is not None:
        cu_delta = round(usage_before["balance"] - usage_after["balance"], 4)

    summary = {
        "run_id": run_id,
        "job_file": str(job_path),
        "gpu_requested": gpu,
        "gpu_candidates": gpu_candidates,
        "alloc_attempts": len(alloc_attempts),
        "alloc_log": alloc_attempts,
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

    bar = cyan("=" * 60)
    print(f"\n{bar}")
    print(f"{bold('Output dir')} : {out_dir}")
    gpu_line = green(bold(gpu)) if not error_msg else yellow(gpu)
    print(f"{bold('GPU       ')} : {gpu_line}  (attempts: {len(alloc_attempts)})")
    print(f"{bold('Wall time ')} : {wall_sec}s")
    print(
        f"{bold('CU before ')} : {usage_before['balance']}  ->  after: {usage_after['balance']}  "
        f"(used: {cyan(str(cu_delta))})"
    )
    print(f"{bold('Active VMs')} : {usage_after['active_assignments']}")
    if error_msg:
        print(f"{bold('Status   ')} : {red('error')}")
    else:
        print(f"{bold('Status   ')} : {green('ok')}")
    print(bar)

    if error_msg:
        sys.exit(1)


if __name__ == "__main__":
    main()
