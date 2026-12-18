#!/usr/bin/env python3
"""Stitch MiniMax H3 shot MP4s into a polished short film with transitions & optional unified BGM.

Features:
  - Per-shot optional `trim_start` / `trim_end` (seconds) in job.json
  - Smooth visual xfade transitions (--transition fade/dissolve/wipeleft/none, --transition-sec 0.35)
  - Smooth audio acrossfade between clips (eliminates abrupt audio snaps)
  - Optional continuous external BGM (--bgm track.mp3) with automatic dialogue ducking & tail fade-out
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path


def probe_duration(path: Path) -> float:
    out = subprocess.check_output(
        [
            "ffprobe",
            "-v", "error",
            "-show_entries", "format=duration",
            "-of", "default=noprint_wrappers=1:nokey=1",
            str(path),
        ],
        text=True,
    ).strip()
    return float(out)


def main() -> None:
    parser = argparse.ArgumentParser(description="Stitch rendered MiniMax H3 shots into one polished MP4.")
    parser.add_argument("job", type=Path, help="Path to job.json")
    parser.add_argument("run_dir", type=Path, help="Output directory containing <shot_id>.mp4 files")
    parser.add_argument("--out", type=Path, default=None, help="Output MP4 path (default: <run_dir>/final.mp4)")
    parser.add_argument(
        "--transition",
        default="fade",
        help="ffmpeg xfade transition name (e.g. fade, dissolve, fadeblack, wipeleft, none). Default: fade",
    )
    parser.add_argument(
        "--transition-sec",
        type=float,
        default=0.35,
        help="Visual & audio crossfade duration in seconds (default: 0.35)",
    )
    parser.add_argument("--bgm", type=Path, default=None, help="Optional unified BGM audio file (mp3/wav/m4a)")
    parser.add_argument("--bgm-volume", type=float, default=0.18, help="Base BGM volume before ducking (default: 0.18)")
    args = parser.parse_args()

    job = json.loads(args.job.read_text(encoding="utf-8"))
    run_dir = args.run_dir.resolve()
    out_path = (args.out or (run_dir / "final.mp4")).resolve()

    shots_meta: list[tuple[Path, float, float, float]] = []
    missing: list[str] = []
    for shot in job.get("shots", []):
        clip = run_dir / f"{shot['id']}.mp4"
        if not clip.is_file():
            missing.append(str(clip))
            continue
        raw_dur = probe_duration(clip)
        t_start = float(shot.get("trim_start", 0.0))
        t_end = float(shot.get("trim_end", raw_dur))
        eff_dur = max(0.5, min(t_end, raw_dur) - t_start)
        shots_meta.append((clip, t_start, t_start + eff_dur, eff_dur))

    if missing:
        print("Missing rendered clips:", file=sys.stderr)
        for p in missing:
            print(f"  - {p}", file=sys.stderr)
        sys.exit(1)
    if not shots_meta:
        print("No shots defined in job.json.", file=sys.stderr)
        sys.exit(1)

    use_xfade = args.transition.lower() != "none" and args.transition_sec > 0 and len(shots_meta) > 1
    trans_sec = args.transition_sec if use_xfade else 0.0

    cmd: list[str] = ["ffmpeg", "-y"]
    for clip, _, _, _ in shots_meta:
        cmd += ["-i", str(clip)]

    bgm_idx: int | None = None
    if args.bgm is not None:
        bgm_path = args.bgm.resolve()
        if not bgm_path.is_file():
            print(f"BGM file not found: {bgm_path}", file=sys.stderr)
            sys.exit(1)
        bgm_idx = len(shots_meta)
        cmd += ["-stream_loop", "-1", "-i", str(bgm_path)]

    filters: list[str] = []
    # Normalize each clip's video/audio timestamps and apply optional trim
    for i, (_, t_start, t_end, _) in enumerate(shots_meta):
        filters.append(
            f"[{i}:v]trim=start={t_start:.3f}:end={t_end:.3f},setpts=PTS-STARTPTS,fps=24,format=yuv420p[v{i}]"
        )
        filters.append(
            f"[{i}:a]atrim=start={t_start:.3f}:end={t_end:.3f},asetpts=PTS-STARTPTS,aresample=32000,aformat=channel_layouts=stereo[a{i}]"
        )

    if len(shots_meta) == 1:
        v_out, a_out = "v0", "a0"
        total_dur = shots_meta[0][3]
    elif use_xfade:
        cur_v, cur_a = "v0", "a0"
        elapsed = shots_meta[0][3]
        for i in range(1, len(shots_meta)):
            offset = max(0.0, elapsed - trans_sec)
            next_v = f"xv{i}"
            next_a = f"xa{i}"
            filters.append(
                f"[{cur_v}][v{i}]xfade=transition={args.transition}:duration={trans_sec:.3f}:offset={offset:.3f}[{next_v}]"
            )
            filters.append(
                f"[{cur_a}][a{i}]acrossfade=d={trans_sec:.3f}:c1=tri:c2=tri[{next_a}]"
            )
            cur_v, cur_a = next_v, next_a
            elapsed = offset + shots_meta[i][3]
        v_out, a_out = cur_v, cur_a
        total_dur = elapsed
    else:
        v_inputs = "".join(f"[v{i}]" for i in range(len(shots_meta)))
        a_inputs = "".join(f"[a{i}]" for i in range(len(shots_meta)))
        filters.append(f"{v_inputs}concat=n={len(shots_meta)}:v=1:a=0[vcat]")
        filters.append(f"{a_inputs}concat=n={len(shots_meta)}:v=0:a=1[acat]")
        v_out, a_out = "vcat", "acat"
        total_dur = sum(m[3] for m in shots_meta)

    if bgm_idx is not None:
        fade_start = max(0.0, total_dur - 1.5)
        filters.append(
            f"[{bgm_idx}:a]atrim=0:{total_dur:.3f},asetpts=PTS-STARTPTS,"
            f"aresample=32000,aformat=channel_layouts=stereo,"
            f"volume={args.bgm_volume:.3f},afade=t=out:st={fade_start:.3f}:d=1.5[bgm]"
        )
        filters.append(f"[{a_out}]asplit=2[voice_sc][voice_mix]")
        filters.append(
            "[bgm][voice_sc]sidechaincompress=threshold=0.04:ratio=4:attack=25:release=350[bgm_duck]"
        )
        filters.append(
            "[voice_mix][bgm_duck]amix=inputs=2:duration=first:dropout_transition=2:normalize=0[a_final]"
        )
        a_out = "a_final"

    cmd += [
        "-filter_complex", ";".join(filters),
        "-map", f"[{v_out}]",
        "-map", f"[{a_out}]",
        "-c:v", "libx264",
        "-pix_fmt", "yuv420p",
        "-crf", "18",
        "-c:a", "aac",
        "-b:a", "192k",
        str(out_path),
    ]

    print(f"[stitch] {len(shots_meta)} clips | transition={args.transition} ({trans_sec}s) | bgm={args.bgm or 'none'} -> {out_path}", flush=True)
    subprocess.run(cmd, check=True)
    print(f"[done] Stitched {len(shots_meta)} clips (~{total_dur:.2f}s) -> {out_path}", flush=True)


if __name__ == "__main__":
    main()
