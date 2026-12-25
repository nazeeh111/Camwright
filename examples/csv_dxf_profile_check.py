#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Resize a failing roller cam, export its profile ZIP, and verify the CSV and DXF files.

The bundled rejected project (20 mm base, 5 mm roller) exceeds its pressure-angle
limit on both the rise and return. This script runs the pressure sizing guide,
tests the guide's trial base against the base 0.001 mm below it with the roller
fixed at 5 mm, exports and replays the passing profile ZIP, and reads cam.csv,
pitch.csv, cam.dxf, and pitch.dxf back using only the standard library.

The readback verifies that the CSV profile closes at 360 degrees, the pitch curve
stays one roller radius from the cam surface, the cam radius spans base to base
plus lift, and each DXF polyline matches the CSV vertices with its closed flag set.

Runs in a temporary directory. Requires Python 3.12+ and the standard library only.

Run from the repository root:

    python3 examples/csv_dxf_profile_check.py
"""

import csv
import io
import json
import math
import subprocess
import sys
import tempfile
import zipfile
from fractions import Fraction
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
REJECTED = ROOT / "camwright" / "examples" / "rejected.json"
ROLLER_MM = 5.0
BASES = ("22.020", "22.021")


def camwright(*args):
    proc = subprocess.run(
        [sys.executable, "-m", "camwright", *map(str, args)],
        cwd=ROOT, capture_output=True, text=True, timeout=60,
    )
    if proc.returncode != 0:
        sys.stderr.write(proc.stderr)
        raise SystemExit(f"camwright {args[0]} exited {proc.returncode}")
    return json.loads(proc.stdout)


def read_csv(archive, name):
    rows = list(csv.DictReader(io.StringIO(archive.read(name).decode("utf-8"))))
    return [(Fraction(r["angle_deg_exact"]), r["x_mm"], r["y_mm"]) for r in rows]


def read_dxf_polyline(archive, name):
    lines = archive.read(name).decode("ascii").splitlines()
    pairs = [(lines[i].strip(), lines[i + 1].strip()) for i in range(0, len(lines) - 1, 2)]
    start = next(i for i, (code, value) in enumerate(pairs) if code == "0" and value == "LWPOLYLINE")
    closed = None
    xs, ys = [], []
    for code, value in pairs[start + 1:]:
        if code == "0":
            break
        if code == "70" and closed is None:
            closed = int(value) & 1 == 1
        elif code == "10":
            xs.append(value)
        elif code == "20":
            ys.append(value)
    return list(zip(xs, ys)), closed


def radius(x, y):
    return math.hypot(float(x), float(y))


def main():
    rejected = json.loads(REJECTED.read_text())
    lift = max(float(s["end_mm"]) for s in rejected["segments"])

    check = camwright("check", REJECTED, "--summary")
    guide = check["pressure_guide"]
    print(f"bundled project: base {rejected['base_radius']} mm, roller {rejected['roller_radius']} mm, "
          f"lift {lift:g} mm, check {check['result']['status']}")
    print(f"pressure guide: zero-lift pitch at least {guide['minimum_pitch_mm']['lower']} mm, "
          f"trial base {guide['trial_base_mm']} mm")

    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp)
        camwright("explore", REJECTED, "--base-radii", ",".join(BASES),
                  "--roller-radii", rejected["roller_radius"], "--out", work / "grid.json")
        grid = json.loads((work / "grid.json").read_text())
        for c in grid["candidates"]:
            print(f"  base {c['base_radius']} mm, roller {c['roller_radius']} mm: {c['status']}")

        selected = camwright("select", work / "grid.json", "--project", REJECTED, "--out", work / "trial.json")
        trial = json.loads((work / "trial.json").read_text())
        print(f"selected base {trial['base_radius']} mm, rechecked {selected['status']}")

        exported = camwright("export", work / "trial.json", "--out", work / "profile.zip")
        summary = exported["summary"]
        print(f"export {exported['status']}: {summary['vertices']} vertices, CAD {summary['cad_status']}, "
              f"cam bound {float(summary['maximum_cam_bound_mm']):.6f} mm, "
              f"pitch bound {float(summary['maximum_pitch_bound_mm']):.6f} mm")
        replay = camwright("replay", work / "profile.zip")
        print(f"replay: {replay['status']}")

        with zipfile.ZipFile(work / "profile.zip") as archive:
            cam = read_csv(archive, "cam.csv")
            pitch = read_csv(archive, "pitch.csv")
            dxf = {name: read_dxf_polyline(archive, name) for name in ("cam.dxf", "pitch.dxf")}

    problems = []
    if [a for a, _, _ in cam] != [a for a, _, _ in pitch]:
        problems.append("cam.csv and pitch.csv use different angles")
    angles = [a for a, _, _ in cam]
    if angles[0] != 0 or angles[-1] != 360 or any(b <= a for a, b in zip(angles, angles[1:])):
        problems.append("angles do not increase from 0 to 360 degrees")
    if cam[0][1:] != cam[-1][1:] or pitch[0][1:] != pitch[-1][1:]:
        problems.append("CSV profile does not close")

    gaps = [math.hypot(float(px) - float(cx), float(py) - float(cy))
            for (_, cx, cy), (_, px, py) in zip(cam, pitch)]
    worst_gap = max(abs(g - ROLLER_MM) for g in gaps)

    cam_r = [radius(x, y) for _, x, y in cam]
    pitch_r = [radius(x, y) for _, x, y in pitch]
    new_base = float(trial["base_radius"])

    print(f"cam.csv: {len(cam)} rows, closed at 360 degrees, radius {min(cam_r):.6f} to {max(cam_r):.6f} mm")
    print(f"pitch.csv: {len(pitch)} rows, radius {min(pitch_r):.6f} to {max(pitch_r):.6f} mm")
    print(f"roller centre offset from cam surface: {min(gaps):.9f} to {max(gaps):.9f} mm")

    for name, rows in (("cam.dxf", cam), ("pitch.dxf", pitch)):
        points, closed = dxf[name]
        same = points == [(x, y) for _, x, y in rows[:-1]]
        print(f"{name}: {len(points)} vertices, closed flag {'set' if closed else 'missing'}, "
              f"matches CSV without the repeated closing row: {'yes' if same else 'no'}")
        if not closed or not same:
            problems.append(f"{name} does not match the CSV profile")

    if worst_gap > 1e-9:
        problems.append("pitch curve is not one roller radius from the cam curve")
    if abs(min(cam_r) - new_base) > 1e-9 or abs(max(cam_r) - new_base - lift) > 1e-9:
        problems.append("cam radius does not run from the base to the base plus the lift")

    if problems:
        for p in problems:
            print("problem:", p)
        return 1
    print("CSV and DXF readback agrees with the selected design")
    return 0


if __name__ == "__main__":
    sys.exit(main())
