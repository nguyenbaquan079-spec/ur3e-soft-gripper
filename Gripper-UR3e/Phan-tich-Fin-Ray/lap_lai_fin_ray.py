"""Screen jaw mounting changes on narrow, offset specimens using the same TPU section."""

import argparse
from dataclasses import dataclass
from pathlib import Path

import numpy as np

from mo_phong_fin_ray import (
    Case, Model, PIVOT_SPAN, PIVOT_TO_ROOT, rigid_angle, section_mesh, write_csv,
)


@dataclass(frozen=True)
class Section:
    width: int
    height: int
    inset: int
    offset: int
    pivot_height: int = 132
    modulus: int = 12
    penalty: float = 0.5
    extra_curve: int = 0
    back_reinforcement: float = 1.0

    def case(self, angle):
        return Case("row", width=self.width, height=self.height, offset=self.offset,
                    pivot_h=self.pivot_height, modulus=self.modulus, penalty=self.penalty,
                    angle=angle)


def section_cases(batch):
    if batch == "screen":
        for width, height in ((110, 80), (120, 85), (130, 90)):
            for inset in (0, 4, 8):
                for offset in (-8, -5, 5, 8):
                    yield Section(width, height, inset, offset), (21, 24, 27)
        for inset in (0, 4, 8):
            for offset in (-8, -5, 5, 8):
                yield Section(150, 100, inset, offset), (16, 18, 21, 24, 27)
        for inset in (0, 4, 8):
            for offset in (-8, 8):
                yield Section(170, 110, inset, offset), (13, 16, 18, 21, 24)
        return
    if batch == "height":
        for width, height in ((120, 85), (150, 100)):
            for inset in (0, 8) if width == 120 else (0,):
                for offset in (-5, 5):
                    for pivot_height in (126, 129, 135, 138):
                        yield Section(width, height, inset, offset, pivot_height), (21, 24, 27)
        return
    if batch == "curve":
        for width, height, insets, angles in (
            (110, 80, (0, 4), (24, 27)), (120, 85, (0, 4), (21, 24, 27)),
            (150, 100, (0,), (18, 21, 24)),
        ):
            for inset in insets:
                for offset in (-8, -5, 5, 8):
                    for curve in (6, 12):
                        yield Section(width, height, inset, offset, extra_curve=curve), angles
        return
    if batch == "confirm":
        for width, height in ((110, 80), (120, 85), (150, 100)):
            for offset in (-8, -5, 5, 8):
                if width == 150:
                    yield Section(width, height, 0, offset), (21, 24, 27)
                else:
                    yield Section(width, height, 4, offset, extra_curve=12), (24, 27)
                    yield Section(width, height, 8, offset, extra_curve=12), (27,)
        return
    if batch == "extreme":
        for width, height in ((90, 75), (100, 80)):
            for offset in (-8, 8):
                yield Section(width, height, 4, offset, extra_curve=12), (24, 27)
                yield Section(width, height, 8, offset, extra_curve=12), (27, 30)
        return
    if batch == "extreme-reinforced":
        for width, height in ((90, 75), (100, 80)):
            for offset in (-8, 8):
                yield Section(width, height, 4, offset, extra_curve=12, back_reinforcement=1.8), (24, 27)
        return
    if batch == "sensitivity":
        for width, height, inset, curve, angles in (
            (120, 85, 4, 12, (27,)), (150, 100, 0, 0, (24,)),
        ):
            for offset in (-8, 8):
                for pivot_height, modulus, penalty in ((129, 12, .5), (135, 12, .5), (132, 12, .25),
                                                       (132, 18, .5)):
                    yield Section(width, height, inset, offset, pivot_height, modulus, penalty, curve), angles
                    if width == 120:
                        yield Section(width, height, inset, offset, pivot_height, modulus, penalty,
                                      curve, back_reinforcement=1.8), angles
        return
    if batch == "reinforce":
        for width, height in ((110, 80), (120, 85)):
            for offset in (-8, 8):
                for curve, factor in ((6, 1.0), (6, 1.8), (12, 1.8), (12, 2.4)):
                    yield Section(width, height, 4, offset, extra_curve=curve,
                                  back_reinforcement=factor), (24, 27)
        return
    if batch == "centering":
        for width, height in ((110, 80), (120, 85), (150, 100)):
            for offset in (-5, 0, 5):
                if width == 150:
                    yield Section(width, height, 0, offset), (24,)
                else:
                    yield Section(width, height, 4, offset, extra_curve=12, back_reinforcement=1.8), (27,)
        return
    for width, height in ((110, 80), (120, 85), (130, 90), (150, 100), (170, 110)):
        for offset in (-8, -5, 0, 5, 8):
            if width <= 130:
                for inset in (0, 4, 8):
                    yield Section(width, height, inset, offset), (24, 27)
            else:
                yield Section(width, height, 0, offset), (16, 18, 21, 24, 27)


def mounted_model(mesh, inset, extra_curve=0, back_reinforcement=1.0):
    xy, tri, weight = mesh
    mounted = xy - (inset, 0)
    fraction = np.clip((xy[:, 1] - PIVOT_TO_ROOT - 60) / 50, 0, 1)
    mounted[:, 0] -= extra_curve * fraction**2 * (3 - 2*fraction)
    if extra_curve:
        outer = np.flatnonzero(weight)
        pairs = np.sort(np.concatenate((tri[:, (0, 1)], tri[:, (1, 2)], tri[:, (2, 0)])), axis=1)
        edges, counts = np.unique(pairs, axis=0, return_counts=True)
        ends = edges[(counts == 1) & np.isin(edges, outer).all(axis=1)]
        length = np.linalg.norm(np.diff(mounted[ends], axis=1)[:, 0], axis=1)
        weight = np.bincount(ends.ravel(), np.repeat(length / 2, 2), minlength=len(xy))
    model = Model(mounted, tri, weight)
    if back_reinforcement > 1:
        # At unchanged Poisson ratio, the Neo-Hookean energy scales linearly
        # with E. This changes only the local membrane stiffness of the back.
        centroids = xy[tri].mean(axis=1)
        lengthwise = centroids[:, 1] - PIVOT_TO_ROOT
        outer_points = xy[weight > 0]
        back_edge = np.max(np.where(
            abs(outer_points[None, :, 1] - centroids[:, None, 1]) <= 1.5,
            outer_points[None, :, 0], -np.inf), axis=1)
        depth = back_edge - centroids[:, 0]
        taper = np.minimum(np.clip((lengthwise - 17)/12, 0, 1),
                           np.clip((88 - lengthwise)/12, 0, 1))
        strip = np.clip((5 - depth)/2, 0, 1)
        local_scale = 1 + (back_reinforcement - 1)*taper*strip
        model.volume *= local_scale
    return model


def contact_run(model, section, targets, pulls, open_angle=-22):
    # Inset translates the clamp in the rotating jaw frame, preserving pivot and finger geometry.
    pivot = np.array((PIVOT_SPAN / 2, 0))
    steps = sorted(set(np.arange(open_angle, max(targets), 3)).union(targets))
    history = []
    points, old_angle = None, open_angle
    closure_clearance = np.inf
    for angle in steps:
        case = section.case(angle)
        if points is not None:
            points = (points - pivot) @ rigid_angle(angle - old_angle).T + pivot
        solution = model.solve(case, angle, 0, points)
        points, old_angle = solution[0], angle
        closure_clearance = min(closure_clearance, case.pivot_h - points[:, 1].max())
        if angle not in targets:
            continue
        for pull in pulls:
            if pull > 0:
                solution = model.solve(case, angle, pull, solution[0])
            row = model.sample(case, angle, pull, solution)
            # Use node-level normal forces to flag local loading and underside engagement.
            forces = solution[1][0]
            lower = solution[0][:, 1] > case.center(pull)[1]
            arm = solution[0] - pivot
            row.update(inset_mm=section.inset,
                       extra_curve_mm=section.extra_curve,
                       back_reinforcement=section.back_reinforcement,
                       closure_tray_gap_mm=closure_clearance,
                       moment_friction_per_mu_Nmm=-np.sum(arm[:, 1]*forces[:, 1] + arm[:, 0]*forces[:, 0]),
                       underside_normal_fraction=forces[lower, 1].sum() /
                       max(np.abs(forces[:, 1]).sum(), 1e-9))
            history.append(row)
    return history


def main(args):
    mesh = section_mesh(args.step, args.size)
    models = {}
    rows = []
    pulls = np.arange(0, 3.001, args.pull_step)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    for section, angles in section_cases(args.batch):
        if ((args.width and section.width not in args.width)
                or (args.inset and section.inset not in args.inset)
                or (args.offset and section.offset not in args.offset)
                or (args.curve and section.extra_curve not in args.curve)
                or (args.reinforcement and section.back_reinforcement not in args.reinforcement)):
            continue
        mount = section.inset, section.extra_curve, section.back_reinforcement
        if mount not in models:
            models[mount] = mounted_model(mesh, *mount)
            models[mount].verify_derivatives()
        history = contact_run(models[mount], section, angles, pulls)
        rows.extend(history)
        write_csv(args.output, rows)
        print(section, "max support", round(max(r["Fup_mu0_N"] for r in history), 2), flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("step", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--size", type=float, default=1.3)
    parser.add_argument("--batch",
                        choices=("screen", "height", "curve", "fine", "confirm", "extreme", "extreme-reinforced",
                                 "sensitivity", "reinforce", "centering"),
                        default="screen")
    parser.add_argument("--width", type=int, action="append")
    parser.add_argument("--inset", type=int, action="append")
    parser.add_argument("--curve", type=int, action="append")
    parser.add_argument("--offset", type=int, action="append")
    parser.add_argument("--reinforcement", type=float, action="append")
    parser.add_argument("--pull-step", type=float, choices=(0.25, 0.75, 1.5), default=1.5)
    main(parser.parse_args())
