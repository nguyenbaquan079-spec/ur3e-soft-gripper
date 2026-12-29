"""Combine four contact solutions, check drive loads and compare jaw layouts."""

import argparse
from dataclasses import dataclass
from itertools import product
from pathlib import Path

import numpy as np

from lap_lai_fin_ray import mounted_model
from mo_phong_fin_ray import Case, approach_sweep, section_mesh, write_csv
from tong_hop import read_csv, row_capacity


@dataclass(frozen=True)
class Setup:
    label: str
    inset: int = 0
    curve: int = 0
    front_angle: int = 24
    rear_angle: int = 24
    rear_inset: int = 0
    rear_curve: int = 0
    front_back_stiffness: float = 1.0
    rear_back_stiffness: float = 1.0
    jaw_angle: int | None = None


SETUPS = (
    Setup("Gốc 24°"),
    Setup("Đóng thêm 27°", front_angle=27, rear_angle=27),
    Setup("Gá vào 4 mm", inset=4),
    Setup("Gá vào 8 mm", inset=8),
    Setup("Cong thêm 6 mm", curve=6),
    Setup("Cong thêm 12 mm", curve=12),
    Setup("Cong 12 + gá 4", inset=4, curve=12),
    Setup("Cong 12 + gá 4, hàng rộng 21°", inset=4, curve=12, rear_angle=21),
    Setup("Cong 6 + gá 4", inset=4, curve=6),
    Setup("Cong 6 + gá 4, hàng hẹp 27°", inset=4, curve=6, front_angle=27, rear_angle=24),
    Setup("Cong 12 + gá 4, hàng hẹp 27°", inset=4, curve=12, front_angle=27, rear_angle=24),
    Setup("Cong 12 + gá 8, hàng hẹp 27°", inset=8, curve=12, front_angle=27, rear_angle=24),
    Setup("Cong 12 + gá 4 + 27°, hai hàng hẹp", inset=4, curve=12, front_angle=27,
          rear_angle=27, rear_inset=4, rear_curve=12),
    Setup("Cong 6 + gá 4, sống lưng ×1,8", inset=4, curve=6, front_back_stiffness=1.8),
    Setup("Cong 6 + gá 4, sống lưng ×1,8, hàng hẹp 27°", inset=4, curve=6, front_angle=27,
          front_back_stiffness=1.8),
    Setup("Cong 12 + gá 4, sống lưng ×1,8", inset=4, curve=12, front_back_stiffness=1.8),
    Setup("Cong 12 + gá 4, sống lưng ×1,8, hàng hẹp 27°", inset=4, curve=12, front_angle=27,
          front_back_stiffness=1.8),
    Setup("Cong 12 + gá 4, sống lưng ×2,4, hàng hẹp 27°", inset=4, curve=12, front_angle=27,
          front_back_stiffness=2.4),
    Setup("Cong 12 + gá 4, sống lưng ×1,8, hai hàng hẹp", inset=4, curve=12, front_angle=27,
          rear_angle=27, rear_inset=4, rear_curve=12, front_back_stiffness=1.8,
          rear_back_stiffness=1.8, jaw_angle=24),
    Setup("Cong 12 + gá 8, hàng hẹp 30°", inset=8, curve=12, front_angle=30, rear_angle=24),
)


def index(rows):
    fields = ("width_mm", "height_mm", "inset_mm", "offset_mm", "pivot_height_mm",
              "angle_deg", "E_MPa", "contact_penalty_Nmm2", "extra_curve_mm")
    table = {}
    for row in rows:
        key = tuple(float(row.get(name, "0")) for name in fields) + (float(row.get("back_reinforcement", 1)),)
        table.setdefault(key, {})[float(row["pull_mm"])] = row
    return table


def pair(table, width, height, inset, offset, pivot, angle, curve, material=12, penalty=.5, reinforcement=1.0):
    return [table.get((width, height, inset, direction*offset, pivot, angle, material, penalty, curve,
                       reinforcement), {})
            for direction in (-1, 1)]


def linkage(degrees, geometry=(22, 12, 65)):
    """Slider height, positive travel gain and the link's x and z projections."""
    a, b, length = geometry
    angle = np.deg2rad(degrees)
    c, s = np.cos(angle), np.sin(angle)
    x = 80 - a*c - b*s
    with np.errstate(divide="ignore", invalid="ignore"):
        z = np.sqrt(length**2 - x**2)
        gain = a*c + b*s - x*(a*s - b*c)/z
    return 53 - a*s + b*c - z, gain, x, z


def drive_forces(fingers, angle, mu, geometry):
    _, travel_gain, reach, projection = linkage(angle, geometry)
    if not np.isfinite(travel_gain) or travel_gain <= 0 or projection <= 0:
        return np.inf, np.inf, np.inf
    moments = [
        float(row["moment_Nmm"]) + mu*float(row.get("moment_friction_per_mu_Nmm") or 0)
        for row in fingers
    ]
    axial = np.abs([moments[0] + moments[2], moments[1] + moments[3]]) / travel_gain
    rod_force = max(axial)*geometry[2]/projection
    guide_side = abs(axial[1] - axial[0])*reach/projection
    return sum(axial), rod_force, guide_side


def evaluate(front, rear, offset_y, mu, base_angle, geometry):
    pulls = sorted(set.intersection(*(set(f) for f in front + rear)))
    if not pulls:
        return None
    share = .5 + offset_y/80
    supports, drive, pinch, tray, stretches, min_finger = [], [], [], [], [], []
    for pull in pulls:
        fingers = [finger[pull] for finger in front + rear]
        # Both rows need enough support for their share, not merely enough in total.
        supports.append(min(row_capacity(*fingers[:2], mu)/share,
                            row_capacity(*fingers[2:], mu)/(1-share)))
        drive.append(drive_forces(fingers, base_angle, mu, geometry))
        pinch.append(sum(float(row["Fx_N"]) for row in fingers))
        tray.extend(float(row["closure_tray_gap_mm"]) for row in fingers)
        stretches.extend(float(row["stretch_p95"]) for row in fingers)
        min_finger.extend(float(row["Fup_mu0_N"]) for row in fingers)
    return (min(supports), supports[0], *np.max(drive, axis=0), max(pinch), min(tray),
            max(stretches), min(min_finger), len(pulls))


def run_scenarios(table, setups=SETUPS, geometry=(22, 12, 65), material=12, penalty=.5):
    rows = []
    for setup in setups:
        for dimensions in ((90, 75, 150, 100), (100, 80, 150, 100), (110, 80, 150, 100),
                           (120, 85, 150, 100), (130, 90, 150, 100),
                           (120, 85, 170, 110), (120, 85, 120, 85), (110, 80, 110, 80)):
            w1, h1, w2, h2 = dimensions
            for x, relative, y, hc, mu in product((0, 5, 8), (1, -1), (-20, 0, 10, 20),
                                                  (126, 129, 132, 135, 138), (0, .1)):
                if x == 0 and relative == -1:
                    continue
                front = pair(table, w1, h1, setup.inset, x, hc, setup.front_angle, setup.curve,
                             material, penalty, setup.front_back_stiffness)
                rear = pair(table, w2, h2, setup.rear_inset, x*relative, hc, setup.rear_angle, setup.rear_curve,
                            material, penalty, setup.rear_back_stiffness)
                balance = evaluate(front, rear, y, mu, setup.jaw_angle or setup.rear_angle, geometry)
                if balance is None:
                    continue
                cap, initial, axial, rod, side, pinch, tray, stretch, min_finger, count = balance
                rows.append(dict(configuration=setup.label, front_width_mm=w1, front_height_mm=h1,
                                 rear_width_mm=w2, rear_height_mm=h2, offset_front_mm=x,
                                 offset_rear_mm=x*relative, CG_toward_front_mm=y, pivot_height_mm=hc,
                                 front_angle_deg=setup.front_angle, rear_angle_deg=setup.rear_angle,
                                 jaw_angle_deg=setup.jaw_angle or setup.rear_angle,
                                 front_inset_mm=setup.inset, rear_inset_mm=setup.rear_inset,
                                 front_extra_curve_mm=setup.curve, rear_extra_curve_mm=setup.rear_curve,
                                 front_back_stiffness=setup.front_back_stiffness,
                                 rear_back_stiffness=setup.rear_back_stiffness,
                                 modulus_MPa=material, penalty_Nmm2=penalty, mu=mu,
                                 minimum_support_N=cap, initial_support_N=initial,
                                 maximum_screw_N=axial, maximum_rod_N=rod, maximum_guide_side_N=side,
                                 total_horizontal_normal_N=pinch, minimum_tray_gap_mm=tray,
                                 stretch_p95_max=stretch, minimum_finger_normal_up_N=min_finger, pull_states=count))
    return rows


def drive_grid():
    angles = np.linspace(-22, 27, 99)
    for a, b, length in product(range(18, 31, 2), range(8, 21, 2), range(60, 77)):
        geom = a, b, length
        positions, gain, _, projection = linkage(angles, geom)
        if not np.isfinite(gain).all() or projection.min() < 15 or gain.min() < 1:
            continue
        stroke = positions[0] - positions[-1]
        if stroke <= 40:
            yield dict(a_mm=a, b_mm=b, rod_mm=length, stroke_mm=stroke, open_projection_mm=projection[0],
                       min_gain_18_to_27_mm_rad=gain[angles >= 18].min(),
                       guide_ratio_24=linkage(24, geom)[2]/linkage(24, geom)[3])


def openings(step):
    mesh = section_mesh(step, 1.85)
    rows = []
    for inset, curve in ((0, 0), (4, 0), (8, 0), (0, 6), (0, 12), (4, 6), (4, 12), (8, 12)):
        model = mounted_model(mesh, inset, curve)
        for theta, width, offset in product((-24, -22, -20, -19, -17), (110, 120, 130, 150, 170), (0, 5, 8)):
            results = [approach_sweep(model, Case("entry", width=width, height=height, offset=offset), theta)
                       for height in (80, 85, 100, 115)]
            rows.append(dict(inset_mm=inset, extra_curve_mm=curve, angle_deg=theta, width_mm=width,
                             offset_mm=offset, min_entry_gap_mm=min(results)))
    return rows


def main(args):
    args.output.mkdir(parents=True, exist_ok=True)
    if args.step:
        write_csv(args.output / "khe_ho_tiep_can.csv", openings(args.step))
        write_csv(args.output / "quet_thong_so_thanh_truyen.csv", list(drive_grid()))
    if args.inputs:
        data = [row for file in args.inputs for row in read_csv(file)]
        table = index(data)
        rows = [row for material, penalty in ((12, .5), (12, .25), (18, .5))
                for row in run_scenarios(table, geometry=args.geometry, material=material, penalty=penalty)]
        if rows:
            write_csv(args.output / "so_sanh.csv", rows)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("inputs", type=Path, nargs="*")
    parser.add_argument("--step", type=Path)
    parser.add_argument("--geometry", type=float, nargs=3, default=(22, 12, 65))
    main(parser.parse_args())
