"""Ideal, uniform and concentric patterns. Dimensions are illustrative only."""
import argparse
import csv
import math
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent

def nearest(pcd, holes, angle):
    """Return angular distance (degrees) and nearest hole centre separation (mm)."""
    if not isinstance(holes, int) or holes < 2 or not math.isfinite(pcd) or pcd <= 0 or not math.isfinite(angle):
        raise ValueError("Expected a positive PCD, integer hole count >= 2 and a finite relative angle")
    residual = abs(math.remainder(angle, 360.0 / holes))
    return residual, pcd * math.sin(math.radians(residual / 2))

def check_and_rows():
    for d in (100, 160, 200, 250, 315, 400):
        for n in (4, 6, 8, 10, 12, 16):
            for degrees in (0, 1, 5, 180 / n, 360 / n, 360 / n + 1):
                residual, distance = nearest(d, n, degrees)
                # Independent cross-check via all candidate hole coordinates
                r = d / 2
                angles = [math.radians(degrees + i * 360 / n) for i in range(n)]
                check = min(math.hypot(r*math.sin(a), r*math.cos(a)-r) for a in angles)
                if abs(distance - check) > 1e-9:
                    raise ArithmeticError((d, n, degrees, distance, check))
                yield d, n, f"{degrees:.6f}", f"{residual:.6f}", f"{distance:.6f}"

if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--example", nargs=3, metavar=("PCD_MM", "N", "DEGREES"))
    args = p.parse_args()
    if args.example:
        d, n, a = args.example
        try:
            angle, offset = nearest(float(d), int(n), float(a))
        except (ValueError, OverflowError) as exc:
            sys.exit(str(exc))
        print(f"Nearest residual {angle:.6f} deg, centre offset {offset:.6f} mm. Geometry only.")
    else:
        rows = list(check_and_rows())
        with (HERE / "offsets.csv").open("w", newline="", encoding="utf-8") as out:
            w = csv.writer(out, lineterminator="\n")
            w.writerow(["pcd_mm", "holes", "rotation_deg", "residual_deg", "nearest_hole_offset_mm"])
            w.writerows(rows)
        print(len(rows), "illustrative cases verified against 2D coordinates")
