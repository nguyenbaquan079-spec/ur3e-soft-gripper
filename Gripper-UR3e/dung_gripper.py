"""CAD source for the UR3e parallel-jaw gripper. All dimensions are in mm."""

import csv
from dataclasses import dataclass
from itertools import combinations
from math import hypot
from pathlib import Path

import cadquery as cq


OUTPUT = Path(__file__).resolve().parent
OPEN_MIN, OPEN_MAX = 100, 210
TOOL_LIMIT_KG = 0.80
WORKPIECE_KG = 1.80
WORKPIECE_COG = (40, 0, 140)  # Assumed example, relative to flange
UNMODELED_GRAMS = 70
UNMODELED_COG = (0, 0, 30)
SHAFT_Z = 29
MOTOR_Y = -36
MOTOR_FACE_X = 19
MOTOR_LENGTH = 67
MOTOR_MASS_G = 101
MOTOR_BOLT_PITCH = 17
BRACKET_THICKNESS = 3
BRACKET_BEAM_HOLES = ((25, -17.5), (38, -17.5))
PULLEY_HUB_X = 22.5
PULLEY_HUB_LENGTH = 3.5
PULLEY_FLANGE_LENGTH = 0.7
PULLEY_TRACK_WIDTH = 6.4
PULLEY_TRACK_RADIUS = 6.11
PULLEY_FLANGE_RADIUS = 7.5
BELT_WIDTH = 6
BELT_OUTER_RADIUS = 7.4
RAIL_Y = 13
RAIL_RADIUS = 5
RAIL_INNER_RADIUS = 3.5
GUIDE_BORE = 6
SUPPORT_X = 139
JAW_OFFSET = 14

METAL = (0.65, 0.72, 0.80)
DARK = (0.25, 0.31, 0.39)
STEEL = (0.76, 0.79, 0.83)
TPU = (0.16, 0.48, 0.57)
PAD = (0.92, 0.59, 0.24)


@dataclass
class Part:
    name: str
    solid: cq.Shape
    material: str
    color: tuple
    grams: float


def part(name, solid, material, color, *, density=None, grams=None):
    mass = solid.Volume() * density / 1000 if grams is None else grams
    return Part(name, solid, material, color, mass)


def block(x, y, z, dx, dy, dz):
    return cq.Workplane("XY").box(dx, dy, dz).val().translate((x, y, z))


def cyl(radius, length, origin, direction=(0, 0, 1)):
    return cq.Solid.makeCylinder(radius, length, origin, direction)


def cylinder_x(radius, length, x, y, z=SHAFT_Z):
    return cyl(radius, length, (x, y, z), (1, 0, 0))


def sleeve(length, x, y, outer, inner):
    return cylinder_x(outer, length, x, y).cut(cylinder_x(inner, length, x, y))


def profile(points, width):
    return cq.Workplane("XZ", origin=(0, width / 2, 49)).polyline(points).close().extrude(width).val()


def motor_drive():
    # Manufacturer front interface with the mounting holes clocked along Y.
    bracket = block(MOTOR_FACE_X + BRACKET_THICKNESS / 2, MOTOR_Y, 28.5,
                    BRACKET_THICKNESS, 29, 31)
    bracket = bracket.fuse(block(30.5, -22, 15, 23, 20, 4))
    bracket = bracket.cut(cylinder_x(3.6, BRACKET_THICKNESS, MOTOR_FACE_X, MOTOR_Y))
    for direction in (-1, 1):
        hole_y = MOTOR_Y + direction * MOTOR_BOLT_PITCH / 2
        bracket = bracket.cut(cylinder_x(1.65, BRACKET_THICKNESS, MOTOR_FACE_X, hole_y))
        # 90-degree countersink keeps the M3 head below the pulley stack.
        bracket = bracket.cut(cq.Solid.makeCone(
            1.65, 3.15, 1.5, (MOTOR_FACE_X + BRACKET_THICKNESS - 1.5, hole_y, SHAFT_Z), (1, 0, 0),
        ))
    for x, y in BRACKET_BEAM_HOLES:
        slot = cq.Workplane("XY", origin=(x, y, 13)).slot2D(5.4, 3.4, angle=90).extrude(4)
        bracket = bracket.cut(slot.val())

    rear_x = MOTOR_FACE_X - MOTOR_LENGTH
    housing = cylinder_x(12.5, MOTOR_LENGTH, rear_x, MOTOR_Y)
    boss = cylinder_x(3.5, 2.5, MOTOR_FACE_X, MOTOR_Y)
    shaft = cylinder_x(2, 10, MOTOR_FACE_X + 2.5, MOTOR_Y)
    shaft = shaft.cut(block(MOTOR_FACE_X + 7.5, MOTOR_Y, SHAFT_Z + 2.5, 10, 5, 2))
    motor = housing.fuse(boss, shaft)
    for direction in (-1, 1):
        hole_y = MOTOR_Y + direction * MOTOR_BOLT_PITCH / 2
        motor = motor.cut(cylinder_x(1.25, 6, MOTOR_FACE_X - 6, hole_y))

    flange_x = PULLEY_HUB_X + PULLEY_HUB_LENGTH
    track_x = flange_x + PULLEY_FLANGE_LENGTH
    end_flange_x = track_x + PULLEY_TRACK_WIDTH
    pulley_length = end_flange_x + PULLEY_FLANGE_LENGTH - PULLEY_HUB_X
    drive = [
        part("Pololu_4845_Envelope", motor, "Pololu published mass", DARK, grams=MOTOR_MASS_G),
        part("Pololu_4845_Motor_Bracket", bracket, "Al 6061", METAL, density=2.70),
    ]
    for y, name, bore_radius in [(0, "Screw_pulley_D6", 3), (MOTOR_Y, "Motor_pulley_D4", 2)]:
        pulley = cylinder_x(5.6, PULLEY_HUB_LENGTH, PULLEY_HUB_X, y).fuse(
            cylinder_x(PULLEY_FLANGE_RADIUS, PULLEY_FLANGE_LENGTH, flange_x, y),
            cylinder_x(PULLEY_TRACK_RADIUS, PULLEY_TRACK_WIDTH, track_x, y),
            cylinder_x(PULLEY_FLANGE_RADIUS, PULLEY_FLANGE_LENGTH, end_flange_x, y),
        )
        pulley = pulley.cut(cylinder_x(bore_radius, pulley_length, PULLEY_HUB_X, y))
        # Pilot hole for the M3 radial screw, facing the motor shaft flat.
        pulley = pulley.cut(cyl(1.25, 5.6, (PULLEY_HUB_X + PULLEY_HUB_LENGTH / 2, y, SHAFT_Z)))
        drive.append(part(name, pulley, "Al 6061, 2GT envelope", METAL, density=2.70))

    belt_x = track_x + (PULLEY_TRACK_WIDTH - BELT_WIDTH) / 2

    def belt_capsule(radius):
        return block(belt_x + BELT_WIDTH / 2, MOTOR_Y / 2, SHAFT_Z,
                     BELT_WIDTH, -MOTOR_Y, 2 * radius).fuse(
            cylinder_x(radius, BELT_WIDTH, belt_x, MOTOR_Y),
            cylinder_x(radius, BELT_WIDTH, belt_x, 0),
        )

    belt = belt_capsule(BELT_OUTER_RADIUS).cut(belt_capsule(PULLEY_TRACK_RADIUS))
    drive.append(part("Timing_belt_112_2GT_6_Envelope", belt, "Elastomer", DARK, density=1.2))
    return drive


def build(opening):
    assert OPEN_MIN <= opening <= OPEN_MAX
    adapter = cyl(31.5, 8, (0, 0, 0))
    flange_holes = [(sx * 50 / 8**0.5, sy * 50 / 8**0.5) for sx in (-1, 1) for sy in (-1, 1)]
    for x, y in flange_holes:
        adapter = adapter.cut(cyl(3.3, 8, (x, y, 0)), cyl(5.75, 4.2, (x, y, 3.8)))
    beam = block(0, 0, 10.5, 290, 43, 5)
    for x in (-10, 10):
        for y in (-11, 11):
            adapter = adapter.cut(cyl(1.65, 4.6, (x, y, 3.4)))
            beam = beam.cut(cyl(2.2, 5, (x, y, 8)))
    for x in (-101, -59, 59, 101):
        pocket = cq.Workplane("XY", origin=(x, 0, 8)).slot2D(32, 20).extrude(5)
        beam = beam.cut(pocket.val())
    for side in (-1, 1):
        for y in (-8, 8):
            beam = beam.cut(cyl(1.7, 5, (side * SUPPORT_X, y, 8)))
    for x, y in BRACKET_BEAM_HOLES:
        # M3 tap drill. Install the bracket screws from the underside of the beam.
        beam = beam.cut(cyl(1.25, 5, (x, y, 8)))
    parts = [
        part("UR3e_Adapter_63", adapter, "Al 6061", METAL, density=2.70),
        part("Crossbeam", beam, "Al 6061", METAL, density=2.70),
    ]

    parts.extend(motor_drive())

    screw = cylinder_x(3, 286, -143, 0)
    parts.append(part("Lead_screw_LH_RH_envelope", screw, "Steel", STEEL, density=7.85))
    for y in (-RAIL_Y, RAIL_Y):
        guide = sleeve(286, -143, y, RAIL_RADIUS, RAIL_INNER_RADIUS)
        parts.append(part(f"Guide_tube_Y{y:+}", guide, "Al 7075 hard-anodized", STEEL, density=2.81))

    # Right-hand jaw in local coordinates: the inside of the pad is x=0.
    shared_edge = [(3, 81), (5, 75), (6, 65), (10, 47), (14, 27)]
    tpu = profile(
        [(5, 0), (23, 0), (26, 23), (24, 45), (18, 66), (11, 81)]
        + shared_edge + [(10, 10)],
        48,
    )
    tpu = tpu.cut(profile([(15, 17), (21, 22), (20, 42), (15, 63), (11, 68), (15, 45), (18, 27)], 28))
    pad = profile(shared_edge + [(8, 27), (4, 45), (0, 65), (0, 75)], 48)

    for side, label in [(-1, "L"), (1, "R")]:
        end = block(side * SUPPORT_X, 0, 27, 12, 41, 28)
        end_x = side * SUPPORT_X - 6
        for y in (-RAIL_Y, RAIL_Y):
            end = end.cut(cylinder_x(RAIL_RADIUS + 0.05, 12, end_x, y))
        for y in (-8, 8):
            end = end.cut(cyl(1.35, 6, (side * SUPPORT_X, y, 13)))
        end = end.cut(cylinder_x(5, 12, end_x, 0))
        parts.extend([
            part(f"End_support_{label}", end, "PA12", DARK, density=1.05),
            part(f"Screw_support_{label}", sleeve(8, end_x + 2, 0, 5, 3.05), "Bronze", STEEL, density=8.8),
        ])
        center_x = side * (opening / 2 + JAW_OFFSET)
        carriage = block(center_x, 0, 32, 26, 42, 22)
        for y in (-RAIL_Y, 0, RAIL_Y):
            bore = 5 if y == 0 else GUIDE_BORE
            carriage = carriage.cut(cylinder_x(bore, 26, center_x - 13, y))
            radius = 3 if y == 0 else RAIL_RADIUS
            bushing = sleeve(16, center_x - 8, y, bore, radius + 0.05)
            kind = "Lead_nut" if y == 0 else f"Guide_bushing_Y{y:+}"
            material, density = ("Bronze", 8.8) if y == 0 else ("POM", 1.42)
            parts.append(part(f"{kind}_{label}", bushing, material, STEEL, density=density))
        sensor = block(center_x, 0, 46, 18, 38, 6)
        translated = (opening / 2, 0, 0)
        finger, liner = tpu.translate(translated), pad.translate(translated)
        if side == -1:
            finger, liner = finger.mirror("YZ"), liner.mirror("YZ")
        parts.extend([
            part(f"Carriage_{label}", carriage, "POM", METAL, density=1.42),
            part(f"Load_sensor_envelope_{label}", sensor, "Sensor mass allowance", DARK, grams=16),
            part(f"Fin_finger_{label}", finger, "TPU", TPU, density=1.21),
            part(f"Replaceable_pad_{label}", liner, "Silicone", PAD, density=1.15),
        ])
    return parts


def validate(parts, gap, pairwise=True):
    by_name = {item.name: item.solid for item in parts}
    opening = by_name["Replaceable_pad_R"].BoundingBox().xmin - by_name["Replaceable_pad_L"].BoundingBox().xmax
    assert abs(opening - gap) < 1e-6, opening
    for item in parts:
        assert item.solid.isValid() and len(item.solid.Solids()) == 1, item.name
    if pairwise:
        for first, second in combinations(parts, 2):
            assert first.solid.intersect(second.solid).Volume() < 0.01, (gap, first.name, second.name)
    for side in ("L", "R"):
        carriage = by_name[f"Carriage_{side}"].BoundingBox()
        assert max(abs(carriage.xmin), abs(carriage.xmax)) <= SUPPORT_X - 6 - 1


def export(parts, opening):
    assembly = cq.Assembly(name=f"UR3e_gripper_{opening}mm")
    for item in parts:
        assembly.add(item.solid, name=item.name, color=cq.Color(*item.color))
    path = OUTPUT / f"UR3e_Gripper_{opening}mm.step"
    assembly.export(str(path))
    imported = cq.importers.importStep(str(path)).solids().vals()
    assert len(imported) == len(parts)
    assert all(solid.isValid() for solid in imported)
    assert abs(sum(solid.Volume() for solid in imported) - sum(p.solid.Volume() for p in parts)) < 0.01


def export_mass(parts):
    rows = [(p.name, p.material, p.grams, p.solid.Center().toTuple()) for p in parts]
    rows.append(("Fasteners_wiring_reserve", "Unmodeled allowance", UNMODELED_GRAMS, UNMODELED_COG))
    grams = sum(row[2] for row in rows)
    assert grams <= TOOL_LIMIT_KG * 1000, grams
    cog = [sum(mass * position[i] for _, _, mass, position in rows) / grams for i in range(3)]
    workpiece_grams = WORKPIECE_KG * 1000
    loaded_cog = [
        (grams * cog[i] + workpiece_grams * WORKPIECE_COG[i]) / (grams + workpiece_grams)
        for i in range(3)
    ]
    with (OUTPUT / "Khoi-luong.csv").open("w", encoding="utf-8-sig", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(["Part", "Material_or_allowance", "Mass_g", "CoG_X_mm", "CoG_Y_mm", "CoG_Z_mm"])
        for name, material, mass, position in rows:
            writer.writerow([name, material, round(mass, 2), *(round(value, 2) for value in position)])
        writer.writerow(["TOTAL_TOOL", "", round(grams, 2), *(round(value, 2) for value in cog)])
        writer.writerow(["ASSUMED_WORKPIECE", "", workpiece_grams, *WORKPIECE_COG])
        writer.writerow(["TOTAL_LOADED", "", round(grams + workpiece_grams, 2), *(round(value, 2) for value in loaded_cog)])
    print(f"Tool {grams:.1f} g, CoG {cog}; loaded {(grams + workpiece_grams) / 1000:.3f} kg, CoG offset {hypot(*loaded_cog):.1f} mm")


if __name__ == "__main__":
    export_mass(build(155))
    for gap in range(OPEN_MIN, OPEN_MAX + 1, 5):
        parts = build(gap)
        validate(parts, gap, pairwise=gap in (OPEN_MIN, 155, OPEN_MAX))
        if gap in (OPEN_MIN, OPEN_MAX):
            export(parts, gap)
    for item in parts:
        if item.name in ("Pololu_4845_Motor_Bracket", "Motor_pulley_D4"):
            item.solid.exportStep(str(OUTPUT / f"{item.name}.step"))
