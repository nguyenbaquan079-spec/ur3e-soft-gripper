"""Nonlinear plane-stress analysis of the existing curved Fin Ray CAD section.

Units are N and mm. A right-hand finger is represented in an x-out, z-down plane.
The chicken is a prescribed elliptical section. A penalty supplies normal forces.
Friction is reported as a sensitivity on that solution, never solved as sticking.
"""
import argparse
import csv
from dataclasses import dataclass
from pathlib import Path

import cadquery as cq
import triangle
import numpy as np
from scipy.sparse import coo_matrix, diags
from scipy.sparse.linalg import spsolve


PIVOT_SPAN = 160.0
PIVOT_TO_ROOT = 7.0
SECTION_DEPTH = 32.0
MASS = 1.5
DESIGN_LOAD = 1.5 * MASS * (9.81 + 1.0)
ROW_POSITIONS = (-40.0, 40.0)
OPEN = -11.0
CLOSED = 16.0


def rigid_angle(degrees):
    rad = np.deg2rad(degrees)
    c, s = np.cos(rad), np.sin(rad)
    return np.array(((c, -s), (s, c)))


def section_mesh(step, size):
    shape = cq.importers.importStep(str(step)).val()
    face = next(f for f in shape.Faces()
                if f.geomType() == "PLANE" and abs(f.Center().z) < 1e-6
                and abs(f.normalAt().z) > 0.99)
    boundary_points, segments, holes = [], [], []
    for wire_number, wire in enumerate((face.outerWire(), *face.innerWires())):
        edges = []
        for edge in wire.Edges():
            count = max(3, int(np.ceil(edge.Length() / (0.68 * size))) + 1)
            edges.append(np.array([edge.positionAt(t).toTuple()[:2] for t in np.linspace(0, 1, count)]))
        loop = [edges.pop(0)]
        while edges:
            distances = np.array([[np.linalg.norm(edge[end] - loop[-1][-1]) for end in (0, -1)] for edge in edges])
            idx, backwards = np.unravel_index(np.argmin(distances), distances.shape)
            assert distances[idx, backwards] < 1e-4
            edge = edges.pop(idx)
            loop.append(edge[::-1] if backwards else edge)
        loop = np.concatenate([edge[:-1] for edge in loop])
        if wire_number:
            holes.append(np.mean(loop, axis=0))
        tags = np.arange(len(boundary_points), len(boundary_points) + len(loop))
        segments.extend(zip(tags, np.roll(tags, -1)))
        boundary_points.extend(loop)
    raw = triangle.triangulate({"vertices": np.asarray(boundary_points), "segments": np.asarray(segments),
                                "holes": np.asarray(holes)}, f"pq27a{0.40*size**2}Q")
    triangles = raw["triangles"]
    xy = raw["vertices"]
    xy[:, 0] *= -1
    xy[:, 1] += PIVOT_TO_ROOT
    edges = np.sort(np.concatenate((triangles[:, (0, 1)], triangles[:, (1, 2)],
                                   triangles[:, (2, 0)])), axis=1)
    edges, count = np.unique(edges, axis=0, return_counts=True)
    borders = edges[count == 1]
    adjacency = {}
    for a, b in borders:
        adjacency.setdefault(a, []).append(b)
        adjacency.setdefault(b, []).append(a)
    start = int(np.argmin(xy[:, 1]))
    outline = [start]
    previous = None
    while True:
        follow = next(node for node in adjacency[outline[-1]] if node != previous)
        if follow == start:
            break
        previous = outline[-1]
        outline.append(follow)
        assert len(outline) <= len(xy)
    outline = np.asarray(outline)
    roll = np.roll(outline, -1)
    edge_lengths = np.linalg.norm(xy[outline] - xy[roll], axis=1)
    weights = (edge_lengths + np.roll(edge_lengths, 1)) / 2
    weights = np.bincount(outline, weights, minlength=len(xy))
    # Verify the actual triangulated area against the CAD face.
    area = np.abs(np.linalg.det(xy[triangles[:, 1:]] - xy[triangles[:, :1]])).sum() / 2
    assert abs(area-face.Area()) / face.Area() < 0.007
    return xy, triangles, weights


@dataclass(frozen=True)
class Case:
    label: str
    width: float = 150
    height: float = 100
    modulus: float = 18
    pivot_h: float = 132
    offset: float = 0
    penalty: float = 2.5
    angle: float = CLOSED
    stop: bool = False
    stop_gap: float = 5.0

    @property
    def radius(self):
        return np.array((self.width, self.height)) / 2

    def center(self, pull=0):
        return np.array((self.offset, self.pivot_h - self.height / 2 + pull))


class Model:
    def __init__(self, xy, triangles, boundary_weights):
        self.xy = xy
        self.triangles = triangles
        self.outer = np.flatnonzero(boundary_weights > 0)
        self.weight = boundary_weights
        diff = xy[triangles[:, 1:]] - xy[triangles[:, :1]]
        diff = diff.transpose(0, 2, 1)
        self.volume = abs(np.linalg.det(diff)) * SECTION_DEPTH / 2
        gradient = np.linalg.inv(diff)
        self.gradient = np.concatenate((-gradient.sum(axis=1, keepdims=True), gradient), axis=1)
        self.fixed = xy[:, 1] <= PIVOT_TO_ROOT + 1e-7
        self.free = np.flatnonzero(np.repeat(~self.fixed, 2))
        dofs = (2 * triangles[..., None] + np.arange(2)).reshape(-1, 6)
        self.matrix_row = np.repeat(dofs[:, :, None], 6, axis=2).ravel()
        self.matrix_col = np.repeat(dofs[:, None, :], 6, axis=1).ravel()
        self.shape = (xy.size, xy.size)
        self.tip = (xy[:, 1] >= 108 + PIVOT_TO_ROOT) & (boundary_weights > 0)
        self.back = (xy[:, 1] > 59 + PIVOT_TO_ROOT) & (xy[:, 1] < 76 + PIVOT_TO_ROOT)
        self.back &= (xy[:, 0] > 12) & (boundary_weights > 0)
        assert self.fixed.sum() > 2 and self.tip.any() and self.back.any()

    def reference(self, angle):
        return self.xy @ rigid_angle(angle).T + (PIVOT_SPAN/2, 0)

    def material(self, points, modulus, tangent):
        poisson = 0.48
        shear = modulus / (2 * (1 + poisson))
        lame = modulus * poisson / ((1+poisson) * (1-2*poisson))
        transform = np.einsum("eai,eaj->eij", points[self.triangles], self.gradient)
        a, b, c, d = (transform[:, i, j] for i, j in ((0, 0), (0, 1), (1, 0), (1, 1)))
        determinant = a*d - b*c
        if determinant.min() <= 0.06:
            return np.inf, None, None, None
        log_j = np.log(determinant)
        thickness_log = -log_j
        for _ in range(6):
            thickness2 = np.exp(2 * thickness_log)
            thickness_log -= (shear*(thickness2-1) + lame*(log_j+thickness_log)) / (2*shear*thickness2+lame)
        thickness2 = np.exp(2 * thickness_log)
        log_volume = log_j + thickness_log
        inverse_t = np.stack((d, -c, -b, a), axis=-1).reshape(-1, 2, 2) / determinant[:, None, None]
        c1 = lame * log_volume - shear
        c2 = lame * 2 * shear * thickness2 / (lame + 2 * shear * thickness2)
        energy = shear/2 * ((transform**2).sum((1, 2)) + thickness2 - 3)
        energy += -shear*log_volume + lame/2 * log_volume**2
        energy = np.dot(energy, self.volume)

        piola = shear*transform + c1[:, None, None]*inverse_t
        residual = np.einsum("eij,eaj,e->eai", piola, self.gradient, self.volume)
        gradient = np.zeros_like(points)
        np.add.at(gradient, self.triangles, residual)

        matrix = None
        if tangent:
            projected = np.einsum("eij,eaj->eai", inverse_t, self.gradient)
            local = shear*np.einsum("eaj,ebj,ik->eaibk", self.gradient, self.gradient, np.eye(2))
            local += c2[:, None, None, None, None] * np.einsum("eai,ebk->eaibk", projected, projected)
            local -= c1[:, None, None, None, None] * np.einsum("ebi,eak->eaibk", projected, projected)
            local *= self.volume[:, None, None, None, None]
            matrix = coo_matrix((local.ravel(), (self.matrix_row, self.matrix_col)), shape=self.shape).tocsr()
        return energy, gradient, matrix, transform

    def objective(self, points, case, angle, pull, load, tangent):
        energy, grad, matrix, transform = self.material(points, case.modulus, tangent)
        if grad is None:
            return energy, grad, matrix, None, transform
        response = np.zeros_like(points)
        overlap = np.zeros(len(points))

        if pull is not None:
            ids = self.outer
            normed = (points[ids] - case.center(pull)) / case.radius
            normalized_radius = np.maximum(np.linalg.norm(normed, axis=1), 1e-8)
            gap = case.radius[1] * (normalized_radius - 1)
            active = np.flatnonzero(gap < 0)
            ids = ids[active]
            gap = gap[active]
            normal = (case.radius[1] * normed[active] / case.radius
                      / normalized_radius[active, None])
            stiffness = case.penalty * self.weight[ids]
            energy += 0.5 * np.dot(stiffness, gap**2)
            grad[ids] += (stiffness * gap)[:, None] * normal
            response[ids] = -(stiffness * gap)[:, None] * normal
            overlap[ids] = -gap
            if tangent:
                # Gauss-Newton tangent for unilateral contact. The line search
                # uses the full residual and penalty energy.
                contact = stiffness[:, None, None] * normal[..., None] * normal[:, None, :]
                rows = (2*ids[:, None, None] + np.arange(2)[None, :, None]) + np.zeros((1,1,2), dtype=int)
                cols = (2*ids[:, None, None] + np.arange(2)[None, None, :]) + np.zeros((1,2,1), dtype=int)
                matrix += coo_matrix((contact.ravel(), (rows.ravel(), cols.ravel())), shape=self.shape).tocsr()

        if load is not None:
            energy -= np.sum(points * load)
            grad -= load

        if case.stop:
            # An ideal padded backing fixed to the rigid jaw is active only
            # once the back wall travels past the clearance outward in the jaw frame.
            normal = rigid_angle(angle)[:, 0]
            ids = np.flatnonzero(self.back)
            gap = (points[ids] - self.reference(angle)[ids]) @ normal - case.stop_gap
            active = gap > 0
            ids, gap = ids[active], gap[active]
            stiffness = 8.0 * self.weight[ids]
            energy += 0.5 * np.dot(stiffness, gap**2)
            grad[ids] += (stiffness*gap)[:, None] * normal
            if tangent:
                values = stiffness[:, None, None] * np.outer(normal, normal)[None, :, :]
                dofs = 2 * ids[:, None] + np.arange(2)
                rows = np.repeat(dofs[:, :, None], 2, axis=2)
                cols = np.repeat(dofs[:, None, :], 2, axis=1)
                matrix += coo_matrix((values.ravel(), (rows.ravel(), cols.ravel())), shape=self.shape).tocsr()

        return energy, grad, matrix, (response, overlap), transform

    def solve(self, case, angle, pull, guess, load=None):
        reference = self.reference(angle)
        points = reference.copy() if guess is None else guess.copy()
        points[self.fixed] = reference[self.fixed]
        damping = 0.0
        for count in range(90):
            value, grad, tangent, contact, transform = self.objective(points, case, angle, pull, load, True)
            if grad is None:
                raise RuntimeError(f"Inverted element in the initial guess for {case.label}")
            residual = grad.ravel()[self.free]
            if np.linalg.norm(residual, np.inf) < 0.006:
                return points, contact, transform, float(np.linalg.norm(residual, np.inf))
            tangent = tangent[self.free][:, self.free]
            diagonal = np.maximum(abs(tangent.diagonal()), 1)
            for _ in range(12):
                matrix = tangent if damping == 0 else tangent + diags(damping * diagonal)
                step = spsolve(matrix, -residual)
                slope = step @ residual
                if not np.isfinite(step).all() or slope >= 0:
                    damping = max(1e-5, damping*5)
                    continue
                scale = 1.0
                for _ in range(18):
                    trial = points.ravel().copy()
                    trial[self.free] += scale * step
                    trial = trial.reshape(points.shape)
                    trial_value = self.objective(trial, case, angle, pull, load, False)[0]
                    if trial_value <= value + 1.e-4 * scale * slope + 1.e-9:
                        break
                    scale /= 2
                if scale >= 2**-16:
                    points = trial
                    damping = damping/4 if scale > .75 else max(1e-6, damping)
                    if damping < 1e-7:
                        damping = 0
                    break
                damping = max(1e-5, damping*5)
            else:
                raise RuntimeError(f"Unsuccessful Newton search for {case.label}, {angle=}, {pull=}")
        raise RuntimeError(f"Equilibrium did not converge for {case.label}, {angle=}, {pull=}, {count=}")

    def verify_derivatives(self):
        case = Case("derivative check")
        points = self.reference(12)
        points[:, 0] += 0.05 * points[:, 1]
        vec = np.random.default_rng(221).normal(0, 0.1, points.shape)
        eps = 1.e-5
        _, gradient, tangent, _ = self.material(points, case.modulus, True)
        plus = self.material(points+eps*vec, case.modulus, False)
        minus = self.material(points-eps*vec, case.modulus, False)
        assert abs((plus[0]-minus[0])/(2*eps) - np.sum(gradient*vec)) < 2.e-5
        derivative = (plus[1]-minus[1]).ravel()/(2*eps)
        err = np.linalg.norm(derivative-tangent @ vec.ravel()) / np.linalg.norm(derivative)
        assert err < 1.e-6, err

    def sample(self, case, angle, pull, solution):
        points, (forces, overlap), transform, residual = solution
        x, z = forces.sum(axis=0)
        arm = points - (PIVOT_SPAN/2, 0)
        moment = np.dot(arm[:, 1], forces[:, 0]) - np.dot(arm[:, 0], forces[:, 1])
        largest = np.max(np.linalg.svd(transform, compute_uv=False), axis=1)
        nominal = self.reference(angle)
        toe_open = np.average(points[self.tip, 0]-nominal[self.tip, 0], weights=self.weight[self.tip])
        norm = np.linalg.norm(forces, axis=1)
        return {
            "case": case.label, "width_mm": case.width, "height_mm": case.height,
            "E_MPa": case.modulus, "pivot_height_mm": case.pivot_h, "offset_mm": case.offset,
            "angle_deg": angle, "pull_mm": pull, "contact_penalty_Nmm2": case.penalty,
            "ideal_stop": int(case.stop), "stop_gap_mm": case.stop_gap, "Fx_N": x, "Fup_mu0_N": z,
            "positive_support_N": forces[:, 1].clip(0).sum(),
            "sum_N": norm.sum(), "moment_Nmm": moment, "toe_out_mm": toe_open,
            "stretch_p95": np.percentile(largest, 95) - 1,
            "min_tray_clearance_mm": case.pivot_h + pull - points[:, 1].max(),
            "overlap_max_mm": overlap.max(), "residual_N": residual,
        }


def pull_curve(model, case, pull_steps, angle_steps=13):
    points = None
    old = OPEN
    base = np.array((PIVOT_SPAN/2, 0))
    for angle in np.linspace(OPEN, case.angle, angle_steps):
        if points is not None:
            points = (points-base) @ rigid_angle(angle-old).T + base
        solution = model.solve(case, angle, 0, points)
        points = solution[0]
        old = angle
    states = {0.0: solution}
    for branch in (sorted((p for p in pull_steps if p < 0), reverse=True),
                   sorted(p for p in pull_steps if p > 0)):
        points = states[0.0][0]
        for displacement in branch:
            solution = model.solve(case, case.angle, displacement, points)
            points = solution[0]
            states[displacement] = solution
    history = [model.sample(case, case.angle, pull, states[pull]) for pull in pull_steps]
    poses = [states[pull][0] for pull in pull_steps]
    return history, poses


def toe_load(model, case):
    nominal = model.reference(0)
    force = np.zeros_like(nominal)
    weight = model.weight[model.tip] / model.weight[model.tip].sum()
    points = None
    samples = []
    for value in range(1, 16):
        force[model.tip, 0] = weight * value
        points, _, trans, residual = model.solve(case, 0, None, points, force)
        stretch = np.linalg.svd(trans, compute_uv=False)[:, 0] - 1
        samples.append({
            "case": case.label, "E_MPa": case.modulus, "ideal_stop": int(case.stop),
            "force_N": value, "toe_out_mm": float(np.dot(points[model.tip, 0]-nominal[model.tip, 0], weight)),
            "toe_down_mm": float(np.dot(points[model.tip, 1]-nominal[model.tip, 1], weight)),
            "stretch_p95": np.percentile(stretch, 95), "residual_N": residual,
        })
    return samples


def crosshead(degrees, inward=24, down=7, link=60):
    angle = np.deg2rad(degrees)
    reach = PIVOT_SPAN/2 - inward*np.cos(angle) - down*np.sin(angle)
    disc = link**2 - reach**2
    if disc < 0:
        return np.nan
    return 53 - inward*np.sin(angle) + down*np.cos(angle) - np.sqrt(disc)


def approach_sweep(model, case, angle):
    # Sweep the complete fingers from above until the nominal closing height.
    right = model.reference(angle)[model.outer]
    left = right * (-1, 1)
    envelope = np.concatenate((right, left))
    center = case.center()
    dz = envelope[:, 1] - center[1]
    closest_z = dz - np.clip(dz, 0, 120)
    cross = abs(closest_z) <= case.radius[1]
    radius_x = case.radius[0] * np.sqrt(1-(closest_z[cross]/case.radius[1])**2)
    return float(np.min(abs(envelope[cross, 0]-center[0]) - radius_x))


def write_csv(path, rows):
    with path.open("w", newline="", encoding="utf-8-sig") as file:
        writer = csv.DictWriter(file, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def benchmark(args):
    xy, tri, weight = section_mesh(args.step, args.size)
    model = Model(xy, tri, weight)
    model.verify_derivatives()
    print(f"Validated material gradient and tangent. Mesh {args.size:g} mm: {len(xy)} nodes, {len(tri)} triangles.",
          flush=True)
    args.output.mkdir(parents=True, exist_ok=True)
    cases = [
        Case("nominal"),
        Case("nominal_stop", stop=True),
        Case("soft_12", modulus=12),
        Case("stiff_26", modulus=26),
        Case("narrow_120", width=120),
        Case("wide_170", width=170),
        Case("low_85", height=85),
        Case("tall_115", height=115),
        Case("offset_toward_8", offset=8),
        Case("offset_away_8", offset=-8),
        Case("height_lower_6", pivot_h=126),
        Case("height_higher_6", pivot_h=138),
        Case("more_close_21", angle=21),
        Case("more_close_21_stop", angle=21, stop=True),
        Case("soft_contact_proxy", penalty=0.5),
        Case("high_penalty_check", penalty=8),
        Case("narrow_120_soft", width=120, modulus=12),
        Case("narrow_soft_proxy", width=120, height=85, modulus=12, penalty=.5, offset=-5),
        Case("narrow_soft_proxy_21", width=120, height=85, modulus=12, penalty=.5, offset=-5, angle=21),
        Case("narrow_soft_proxy_24", width=120, height=85, modulus=12, penalty=.5, offset=-5, angle=24),
        Case("narrow_soft_proxy_toward_21", width=120, height=85, modulus=12, penalty=.5, offset=5, angle=21),
        Case("nominal_soft_proxy", modulus=12, penalty=.5),
        Case("wide_lower_angle", width=170, angle=11),
        Case("wide_tall_short_approach", width=170, height=115, angle=13),
        Case("front_135", width=135),
        Case("rear_160", width=160),
        Case("nominal_late_stop_18", stop=True, stop_gap=18),
        Case("nominal_late_stop_24", stop=True, stop_gap=24),
        Case("narrow_soft_proxy_toward_16", width=120, height=85, modulus=12, penalty=.5, offset=5),
        Case("narrow_soft_proxy_toward_24", width=120, height=85, modulus=12, penalty=.5, offset=5, angle=24),
        *[Case(f"rear_soft_{side}_{angle}", modulus=12, penalty=.5, offset=offset, angle=angle)
          for side, offset in (("away", -5), ("toward", 5)) for angle in (16, 21, 24)],
    ]
    batches = {
        "baseline": cases[:16],
        "fine": [c for c in cases if c.label in {"nominal", "nominal_stop", "soft_contact_proxy",
                                                 "wide_170", "narrow_120"}],
        "coarse": cases[:2],
        "extended": cases[16:28],
        "imbalanced": cases[28:],
        "settle": [c for c in cases if c.label in {"nominal", "narrow_soft_proxy",
                                                   "narrow_soft_proxy_21", "narrow_soft_proxy_24"}],
    }
    if args.batch:
        cases = batches[args.batch]
    if args.case:
        cases = [c for c in cases if c.label in args.case]
    samples = np.arange(0, 18.01, 1.5)
    if args.short:
        samples = np.arange(0, 6.01, 1.5)
    if args.settle:
        samples = np.arange(-21, 6.01, 1.5)
    rows = []
    traces = {"reference": xy, "triangles": tri, "outer": model.outer}
    for case in cases:
        records, poses = pull_curve(model, case, samples)
        rows.extend(records)
        traces[case.label] = np.array(poses)
        highest = max(4*(r["Fup_mu0_N"] + .2*abs(r["Fx_N"])) for r in records)
        print(f"{case.label}: initial {records[0]['Fup_mu0_N']:.2f} N per finger normal vertical; "
              f"peak balanced envelope mu=.2 {highest:.2f} N", flush=True)
    if rows:
        write_csv(args.output / f"contact-{args.size:g}.csv", rows)
        np.savez_compressed(args.output / f"poses-{args.size:g}.npz", **traces)
    if args.skip_toe:
        return
    structure = []
    for young in (12, 18, 26):
        for stop in (False, True):
            case = Case(f"tip_{young}_{int(stop)}", modulus=young, stop=stop)
            structure.extend(toe_load(model, case))
            print(f"{case.label}: toe travel {structure[-1]['toe_out_mm']:.2f} mm at 15 N", flush=True)
    write_csv(args.output / f"tip-{args.size:g}.csv", structure)
    layout = []
    for theta in (-11, -15, -17, -19):
        base_angle = crosshead(theta)
        derivative = (crosshead(theta + 0.01) - crosshead(theta - 0.01)) / np.deg2rad(0.02)
        for w in (120, 150, 170):
            for height in (85, 100, 115):
                for offset in (0, 5, 8):
                    case_w = Case("approach", width=w, height=height, offset=offset)
                    layout.append({
                        "open_angle_deg": theta, "width_mm": w, "height_mm": height, "offset_mm": offset,
                        "min_lateral_gap_mm": approach_sweep(model, case_w, theta),
                        "screw_stroke_to_16_mm": base_angle-crosshead(16),
                        "drive_gain_mmradian": derivative,
                    })
    write_csv(args.output / f"approach-{args.size:g}.csv", layout)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("step", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--size", type=float, default=1.3)
    parser.add_argument("--case", action="append")
    parser.add_argument("--batch", choices=("baseline","fine","coarse","extended","imbalanced","settle"))
    parser.add_argument("--short", action="store_true")
    parser.add_argument("--skip-toe", action="store_true")
    parser.add_argument("--settle", action="store_true")
    benchmark(parser.parse_args())
