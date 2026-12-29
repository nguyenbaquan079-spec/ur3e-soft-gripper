"""Parametric UR3e Fin Ray prototype. Dimensions are millimetres, mass is grams."""

import argparse
import csv
import json
from collections import Counter
from dataclasses import dataclass, replace
from itertools import combinations
from math import asin, cos, degrees, hypot, pi, radians, sin, sqrt
from pathlib import Path
from struct import iter_unpack, unpack_from

import cadquery as cq
import numpy as np
from OCP.Bnd import Bnd_Box
from OCP.BRepBndLib import BRepBndLib
from scipy.interpolate import PchipInterpolator
from scipy.optimize import brentq


HERE = Path(__file__).resolve().parent
PIVOT_X, PIVOT_Z = 80.0, 120.0
ROW_Y, CHEEK_Y = 40.0, 18.3
GUIDE_Y = 24.0
OPEN, EMPTY_CLOSE, CLOSE = -22.0, 21.0, 24.0
A, B, LINK = 28.0, 20.0, 76.0
START_THREAD, END_THREAD = 47.0, 104.0
NUT_TOP, NUT_BOTTOM = -17.0, -6.0
STOP_TOP, STOP_BOTTOM = 64.1, 106.9
AL, STEEL, BRASS, TPU, PA = "Al 6061", "Acier", "Laiton", "TPU 95A", "PA-CF"
DENSITY = {AL: 2.70, STEEL: 7.85, BRASS: 8.50, TPU: 1.21, PA: 1.16, "Al 7075": 2.81}
COLORS = {AL: (0.63, .73, .80), STEEL: (.70, .76, .81), BRASS: (.80, .63, .32),
          PA: (.19, .25, .29), TPU: (.15, .49, .57), "Al 7075": (.61, .70, .77)}
SIZES = {"motor": 20, "screw": 40}
BELT_PITCH, BELT_LENGTH = 2.0, 150.0
RESERVE = 34.0
FACE_HOLES = [(sx*25/sqrt(2), sy*25/sqrt(2)) for sx in (-1, 1) for sy in (-1, 1)]
STAND_HOLES = [(sx*24.5, sy*5.0) for sx in (-1, 1) for sy in (-1, 1)]


@dataclass(frozen=True)
class Part:
    name: str
    shape: cq.Shape
    material: str
    mass: float
    color: tuple
    group: str


def part(name, shape, material, group, mass=None, color=None):
    return Part(name, shape, material, shape.Volume()*DENSITY[material]/1000 if mass is None else mass,
                COLORS[material] if color is None else color, group)


def block(x, y, z, dx, dy, dz):
    return cq.Workplane("XY").box(dx, dy, dz).val().translate((x, y, z))


def cyl(r, length, x=0, y=0, z=0, axis=(0, 0, 1)):
    return cq.Solid.makeCylinder(r, length, (x, y, z), axis)


def tube(ro, ri, length, x=0, y=0, z=0, axis=(0, 0, 1)):
    return cyl(ro, length, x, y, z, axis).cut(cyl(ri, length, x, y, z, axis))


def plate_xz(points, y, width):
    return cq.Workplane("XZ", origin=(0, y+width/2, 0)).polyline(points).close().extrude(width).val()


def clean(shape):
    return shape.clean()


def bolt_z(x, y, head_z, diameter, length, head_r, head_h, direction=-1, screw_r=None):
    axis = (0, 0, direction)
    shank = cyl(diameter/2 if screw_r is None else screw_r, length, x, y, head_z, axis)
    head = cyl(head_r, head_h, x, y, head_z, (0, 0, -direction))
    return shank.fuse(head)


def bolt_y(x, y, z, length, radius, head_r, head_h, direction=1):
    return cyl(radius, length, x, y, z, (0, direction, 0)).fuse(
        cyl(head_r, head_h, x, y, z, (0, -direction, 0)))


def angle_pose(angle):
    t = radians(angle)
    reach = PIVOT_X - A*cos(t) - B*sin(t)
    rise = sqrt(LINK**2-reach**2)
    rocker_z = PIVOT_Z - A*sin(t) + B*cos(t)
    return reach, rocker_z, rocker_z-rise


def belt_center():
    r1, r2 = (SIZES[k]*BELT_PITCH/(2*pi) for k in ("motor", "screw"))
    delta = r2-r1

    def length(center):
        arc = asin(delta/center)
        return 2*sqrt(center**2-delta**2) + (pi+2*arc)*r2 + (pi-2*arc)*r1

    return brentq(lambda center: length(center)-BELT_LENGTH, 35, 55)


MOTOR_Y = belt_center()


def adapter():
    flange = cyl(31.5, 6)
    pilot = cyl(15.72, 1.65, z=-1.65)
    bevel = cq.Solid.makeCone(15.37, 15.72, .35, (0, 0, -2))
    flange = flange.fuse(pilot, bevel)
    for x, y in FACE_HOLES:
        flange = flange.cut(cyl(3.3, 7, x, y, -.5))
    for x, y in STAND_HOLES:
        flange = flange.cut(cyl(1.65, 5.05, x, y, 1.0))
    flange = flange.cut(cyl(14.5, 4.2, z=1.8))
    flange = flange.cut(cyl(9.0, 6, 0, 27.8, 0))
    for x in (-8.5, 8.5):
        flange = flange.cut(cyl(3.5, 3, x, -25, 3))
    for side in (-1, 1):
        flange = flange.cut(block(side*25.5, 0, 4.5, 10, 4.2, 3))
    flange = flange.cut(cyl(3, 4, 0, -25, -.01))
    parts = [part("Adapter_ISO9409_50_4_M6", clean(flange), AL, "flange")]
    for i, (x, y) in enumerate(FACE_HOLES, 1):
        parts.append(part(f"M6x12_Flange_{i}", bolt_z(x, y, 6, 6, 12, 5, 6), STEEL, "flange", mass=4.3))
    parts.append(part("Dowel_D6_x8", cyl(3, 8, 0, -25, -4.2), STEEL, "flange"))
    return parts


def motor_hole_points():
    return [(side*8.5, MOTOR_Y) for side in (-1, 1)]


def chassis():
    parts = []
    for side, side_name in ((-1, "L"), (1, "R")):
        # Uprights are wide only across the M4 fastener pair.
        x = side*24.5
        piece = block(x, 0, 19, 8, 16, 26)
        piece = piece.cut(block(x, 0, 19, 9, 5, 19))
        for y in (-5, 5):
            piece = piece.cut(cyl(2.2, 26, x, y, 6))
            parts.append(part(f"M4x35_Adapter_to_Post_{side_name}_{y:+g}",
                              bolt_z(x, y, 36, 4, 35, 3.5, 4, screw_r=1.65), STEEL, "frame", mass=3.8))
        # The central bridge is removable from the two stand-offs.
        parts.append(part(f"Post_{side_name}", clean(piece), AL, "frame"))

    # 4 mm main motor/guide bracket. The motor envelope can shift 1.1 mm along Y.
    outline = [(-29, -24), (-10, -24), (-8, -29), (8, -29), (10, -24), (29, -24),
               (29, 22), (13, 29), (13, MOTOR_Y+8),
               (8, MOTOR_Y+12), (-8, MOTOR_Y+12), (-13, MOTOR_Y+8), (-13, 29), (-29, 22)]
    top = cq.Workplane("XY", origin=(0, 0, 32)).polyline(outline).close().extrude(4).val()
    top = top.cut(cyl(3.7, 4, 0, MOTOR_Y-.9, 32).fuse(
        cyl(3.7, 4, 0, MOTOR_Y+.9, 32), block(0, MOTOR_Y, 34, 7.4, 1.8, 4)))
    top = top.cut(cyl(11.1, 4, 0, 0, 32))
    for x, y in motor_hole_points():
        top = top.cut(cq.Workplane("XY", origin=(x, y, 32)).slot2D(5.3, 3.3, 90).extrude(4).val())
        top = top.cut(cq.Solid.makeCone(3.1, 1.65, 1.65, (x, y, 32)))
    for x, y in STAND_HOLES:
        top = top.cut(cyl(2.2, 4, x, y, 32))
    for y in (-GUIDE_Y, GUIDE_Y):
        top = top.cut(cyl(3.1, 4, 0, y, 32))
        top = top.fuse(tube(4.6, 3.01, 8, 0, y, 36))
    for x in (-16, 16):
        for y in (-11, 12):
            top = top.cut(cyl(5.7, 4, x, y, 32))
    for x in (-14.2, 14.2):
        top = top.cut(cyl(1.65, 4, x, 0, 32))
        top = top.cut(cq.Solid.makeCone(3.15, 1.65, 1.5, (x, 0, 32)))
    for x in (-22, 22):
        for y in (-22.3, 22.3):
            top = top.cut(cyl(1.7, 4, x, y, 32))
    parts.append(part("Motor_and_guide_plate_4mm", clean(top), AL, "frame"))
    # Front and rear cheek profiles are cut from 3 mm plate.
    for y, label in ((-CHEEK_Y, "Front"), (CHEEK_Y, "Rear")):
        outline = [(-28, 47), (-17, 47), (-17, 57), (-37, 76), (-65, 103), (-74, 116),
                   (-85, 116), (-89, 108), (-84, 100), (-68, 88), (-37, 58), (-28, 47)]
        left = plate_xz(outline[:-1], y, 2.6)
        right = left.mirror("YZ")
        # A roof above the slide joins the two cheek legs.
        roof = block(0, y, 46.5, 56, 2.6, 5)
        cheek = left.fuse(right, roof)
        for x in (-PIVOT_X, PIVOT_X):
            # The XZ profile includes a boss centered at the pivot itself.
            boss = cyl(8.5, 2.6, x, y-1.3, PIVOT_Z, (0, 1, 0))
            cheek = cheek.fuse(boss).cut(cyl(6.02, 4, x, y-2, PIVOT_Z, (0, 1, 0)))
            parts.append(part(f"Bushing_D10_{label}_{x:+g}",
                              tube(6, 5.07, 2.6, x, y-1.3, PIVOT_Z, (0, 1, 0)),
                              "Laiton", "frame"))
        for x in (-22, 22):
            sign = 1 if y > 0 else -1
            cleat = block(x, sign*22.3, 43.5, 8, 5.4, 15)
            cleat = cleat.cut(cyl(1.25, 5, x, sign*22.3, 36))
            cleat = cleat.cut(cyl(1.25, 5.5, x, sign*19.55, 47, (0, sign, 0)))
            cheek = cheek.cut(cyl(1.65, 3, x, y-1.5, 47, (0, 1, 0)))
            parts.append(part(f"Cleat_{label}_{x:+g}", clean(cleat), AL, "frame"))
            parts.append(part(f"M3_Top_cleat_{label}_{x:+g}",
                              bolt_z(x, sign*22.3, 32, 3, 8, 2.65, 3, 1, 1.25), STEEL, "frame", 1.1))
            parts.append(part(f"M3_Side_cleat_{label}_{x:+g}",
                              bolt_y(x, sign*17, 47, 8, 1.25, 2.65, 2.9, sign), STEEL, "frame", 1.1))
        parts.append(part(f"Cheek_{label}_2p6mm", clean(cheek), AL, "frame"))
    return parts


def pulley(teeth, y, bore):
    r = teeth*BELT_PITCH/(2*pi)
    core = cyl(r-.40, 6.5, 0, y, 23.0)
    pulley_shape = core.fuse(cyl(r+1.4, .8, 0, y, 22.2), cyl(r+1.4, .8, 0, y, 29.5))
    if y:
        pulley_shape = pulley_shape.fuse(cyl(4.6, 1.5, 0, y, 30.3))
    return clean(pulley_shape.cut(cyl(bore, 12, 0, y, 22)))


def belt():
    small = SIZES["motor"]*BELT_PITCH/(2*pi)
    large = SIZES["screw"]*BELT_PITCH/(2*pi)
    alpha = asin((large-small)/MOTOR_Y)
    outer = []
    inner = []
    for curve, allowance in ((outer, .48), (inner, -.26)):
        for y, radius, start, end in ((MOTOR_Y, small, alpha, pi-alpha),
                                       (0, large, pi-alpha, 2*pi+alpha)):
            curve.extend(((radius+allowance)*cos(t), y+(radius+allowance)*sin(t))
                         for t in np.linspace(start, end, 50))
    # Flange width and belt thickness are checked against nominal pitch envelopes.
    profile = cq.Workplane("XY", origin=(0, 0, 23.15))
    return profile.polyline(outer).close().polyline(inner).close().extrude(6).val()


def drive():
    motor = cyl(12.5, 67, 0, MOTOR_Y, 36).fuse(cyl(3.45, 3, 0, MOTOR_Y, 33))
    motor = motor.fuse(cyl(2, 12.5, 0, MOTOR_Y, 23.5).cut(block(0, MOTOR_Y+2.7, 26, 8, 2, 8)))
    for x, y in motor_hole_points():
        motor = motor.cut(cyl(1.25, 6, x, y, 36))
    result = [part("Motor_Pololu_4845_envelope", motor, STEEL, "drive", 101, (.21, .28, .34)),
              part("Pulley_G2_20T_D4", pulley(20, MOTOR_Y, 2.03), AL, "drive", 5.5),
              part("Pulley_G2_40T_D8", pulley(40, 0, 4.03), AL, "drive", 12.5),
              part("Belt_150_2GT_06_pitch_envelope", belt(), PA, "drive", 2.6)]
    for i, (x, y) in enumerate(motor_hole_points(), 1):
        motor_screw = cq.Solid.makeCone(3.05, 1.25, 1.6, (x, y, 32)).fuse(cyl(1.25, 6.4, x, y, 33.6))
        result.append(part(f"M3x8_Csk_Motor_{i}", motor_screw, STEEL, "drive", .88))
    # Upper axial washer bears against the fixed shoulder. The radial bearing
    # is installed from below, before the threaded lower seat.
    case = tube(10.95, 8.02, 15, z=31).fuse(tube(12.4, 8.02, 3, z=36))
    case = case.fuse(tube(8.08, 5.55, 3, z=36))
    ears = block(0, 0, 38, 33, 7, 4).cut(cyl(8.02, 4.2, z=35.9))
    for x in (-14.2, 14.2):
        ears = ears.cut(cyl(1.25, 4.2, x, 0, 35.9))
        screw = cq.Solid.makeCone(3.1, 1.25, 1.55, (x, 0, 32)).fuse(cyl(1.25, 6, x, 0, 33.55))
        result.append(part(f"M3_Csk_Cartridge_{x:+g}", screw, STEEL, "drive", .8))
    case = case.fuse(ears)
    for x in (-14.2, 14.2):
        case = case.cut(cyl(1.25, 4.2, x, 0, 35.9))
    result.append(part("Screw_bearing_cartridge", clean(case), AL, "drive"))
    result.append(part("Thrust_F8_16M_8x16x5", tube(8, 4.02, 5, z=31), STEEL, "drive", 3.94))
    result.append(part("Radial_688_D8x16x5", tube(8, 4.02, 5, z=39), STEEL, "drive", 3.2))
    result.append(part("Threaded_lower_seat_envelope", tube(8, 5.55, 1, z=44), STEEL, "drive", 1.05))
    result.append(part("Reverse_thrust_bronze_washer", tube(7.45, 4.08, 1.15, z=45), BRASS, "drive"))
    result.append(part("Lower_circlip_and_backup_washer", tube(6.55, 3.64, .8, z=46.17), STEEL, "drive"))
    shaft = cyl(4, END_THREAD-22, z=22).fuse(cyl(6.55, .65, z=30.35))
    shaft = shaft.cut(tube(4.01, 3.61, .8, z=46.17))
    result.append(part("Screw_TR8x2_smooth_journal_and_major_envelope", clean(shaft), STEEL, "drive",
                       cyl(4, START_THREAD-22).Volume()*.00785 +
                       cyl(3.68, END_THREAD-START_THREAD).Volume()*.00785 + .3))
    for y in (-GUIDE_Y, GUIDE_Y):
        result.append(part(f"Guide_D6x4_{y:+g}", tube(3, 2, 81, 0, y, 33), STEEL, "drive"))
        result.append(part(f"Guide_stop_open_{y:+g}", tube(4.7, 3.02, 4, 0, y, STOP_BOTTOM+3), AL, "drive"))
        result.append(part(f"Guide_stop_close_{y:+g}", tube(4.7, 3.02, 4, 0, y, STOP_TOP-13), AL, "drive"))
    return result


def carriage(pin_z, detailed=True):
    bridge = block(0, 0, -6, 18, 54, 6)
    bridge = bridge.cut(cyl(6.1, 4, z=-9.1)).cut(cyl(4.4, 4, z=-6))
    items = []
    for y in (-GUIDE_Y, GUIDE_Y):
        bridge = bridge.fuse(cyl(5.3, 12, 0, y, -9))
        bridge = bridge.cut(cyl(4.05, 13, 0, y, -9.5))
        items.append(part(f"Sleeve_6x8x12_{y:+g}", tube(4, 3.04, 12, 0, y, -9), PA, "slider"))
    for y in (-14.4, -6.5, 6.5, 14.4):
        ear = block(0, y, .2, 12, 3, 7.0).fuse(cyl(6, 3, 0, y-1.5, 0, (0, 1, 0)))
        bridge = bridge.fuse(ear).cut(cyl(2.55, 3.1, 0, y-1.55, 0, (0, 1, 0)))
    for y in (-10.45, 10.45):
        bridge = bridge.cut(block(0, y, .1, 24, 4.6, 11.45))
    for x in (-8.6, 8.6):
        bridge = bridge.cut(cyl(1.25, 7, x, 0, -9.5))
    items.append(part("Crosshead_split_pin_guided", clean(bridge), AL, "slider"))
    nut = tube(6.05, 4.08, 11, z=NUT_TOP).fuse(tube(10.8, 4.08, 2.5, z=-11.5))
    for x in (-8.6, 8.6):
        nut = nut.cut(cyl(1.65, 3, x, 0, -11.7))
    items.append(part("Nut_TR8x2_11mm", clean(nut), BRASS, "slider"))
    if detailed:
        for x in (-8.6, 8.6):
            items.append(part(f"M3_Nut_{x:+g}", bolt_z(x, 0, -11.5, 3, 7.5, 2.38, 2.6, 1, 1.25),
                              STEEL, "slider", .95))
    return [replace(item, shape=item.shape.translate((0, 0, pin_z))) for item in items]


DEPTH = np.array((0, 8, 23, 40, 57, 74, 89, 101, 108))
GRIP = np.array((0, .06, .41, 1.75, 4.4, 8.25, 12.3, 15.65, 16.6))
SPAN = np.array((35, 35.7, 34, 31, 26, 20, 14, 8.6, 4.2))
BACK = PchipInterpolator(DEPTH, GRIP-SPAN)


def remap_finger(profile):
    """Shear the existing throat/pockets and add 0.8 mm to the outer back band."""
    def mapped_wire(wire, add_band=False):
        edges = []
        for original in wire.Edges():
            n = max(3, int(original.Length()/1.3)+1)
            samples = [original.positionAt(float(t)) for t in np.linspace(0, 1, n)]
            points = []
            for p in samples:
                t = np.clip((p.y-60)/50, 0, 1)
                taper = np.minimum(np.clip((p.y-17)/12, 0, 1), np.clip((88-p.y)/12, 0, 1))
                back_band = .8*taper if add_band and 0 <= p.y <= 108 and abs(p.x-BACK(p.y)) < .3 else 0
                points.append(cq.Vector(float(p.x + 12*t**2*(3-2*t) - back_band), p.y, 0))
            vec = points[-1]-points[0]
            straight = max((vec.cross(p-points[0])).Length for p in points) < 1e-5
            edges.append(cq.Edge.makeLine(points[0], points[-1]) if straight else cq.Edge.makeSpline(points))
        return cq.Wire.assembleEdges(edges)

    outside = mapped_wire(profile.outerWire(), True)
    holes = [mapped_wire(hole) for hole in profile.innerWires()]
    return cq.Solid.extrudeLinear(outside, holes, (0, 0, 32))


def fingers(step):
    source = cq.importers.importStep(str(step)).val()
    base = next(face for face in source.Faces()
                if face.geomType() == "PLANE" and abs(face.Center().z) < 1e-7 and abs(face.normalAt().z) > .99)
    result = {}
    for narrow, solid in ((False, source), (True, remap_finger(base))):
        finger = solid.rotate((0, 0, 0), (0, 1, 1), 180).translate((0, -16, 7))
        finger = finger.cut(cyl(5.25, 36, 4 if narrow else 0, -18, 0, (0, 1, 0)))
        for x in (15, 27):
            finger = finger.cut(cyl(1.75, 36, x, -18, 1.9, (0, 1, 0)))
        result[narrow] = clean(finger)
    return result


def shoe(narrow):
    center = 4 if narrow else 0
    shell = block(13.0, 0, .05, 35.0, 36, 12.9).fuse(cyl(6.9, 36, center, -18, 0, (0, 1, 0)))
    shell = shell.cut(block(17.2, 0, 3, 36.8, 32.3, 12.2))
    # Remove excess roof away from the shaft/key and preserve two edge flanges.
    for x, length in ((14.6, 10), (26.4, 7)):
        shell = shell.cut(block(x, 0, -6, length, 19, 5))
    shell = shell.cut(cyl(5.04, 37, center, -18.5, 0, (0, 1, 0)))
    shell = shell.cut(cyl(1.5, 20, center, 0, -8))
    for x in (15, 27):
        shell = shell.cut(cyl(1.65, 37, x, -18.5, 1.9, (0, 1, 0)))
    return clean(shell)


def rotate_right(shape, theta):
    return shape.rotate((0, 0, 0), (0, -1, 0), theta)


def link_blank(length, radius, width):
    outline = [(0, radius), (length, radius), (length, -radius), (0, -radius)]
    link = plate_xz(outline, 0, width)
    for x in (0, length):
        link = link.fuse(cyl(radius, width, x, -width/2, 0, (0, 1, 0)))
    for x in (0, length):
        link = link.cut(cyl(2.55, width+.2, x, -.1-width/2, 0, (0, 1, 0)))
    return clean(link)


def hinge_shaft():
    shaft = tube(5, 3, 118, 0, -59, 0, (0, 1, 0))
    for y, angle in ((-ROW_Y, 3.0), (0, 0), (ROW_Y, 0)):
        pin = cyl(1.51, 12, 0, y, -6)
        shaft = shaft.cut(rotate_right(pin, angle))
    return clean(shaft)


def jaws(angle, digits, detailed=True):
    pieces = []
    pin_x, pin_tip_z, slide_z = angle_pose(angle)
    pivot = (PIVOT_X, 0, PIVOT_Z)
    for side, letter in ((1, "R"), (-1, "L")):
        def transform(shape, theta, dy=0, inset=0):
            transformed = rotate_right(shape.translate((-inset, dy, 0)), theta).translate(pivot)
            return transformed if side == 1 else transformed.mirror("YZ")

        def add(name, shape, material, group, grams=None, color=None):
            pieces.append(part(f"{name}_{letter}", shape, material, group, grams, color))

        add("Axle_D10_7075", transform(hinge_shaft(), angle), "Al 7075", "jaw")
        lever_y = side*10.45
        tower = cyl(7.8, 8, 0, -4, 0, (0, 1, 0))
        grab_hub = cyl(7.2, 10.4, -A, lever_y-5.2, B, (0, 1, 0))
        arm = plate_xz([(3.0, -5), (-29.0, 14.9), (-30.8, 24.9), (-4.5, 6.5)],
                       lever_y/2, 18.5)
        # The rocker is clevis-mounted with its driven link on the face toward the mid-plane.
        arm = arm.fuse(tower, grab_hub)
        arm = arm.cut(cyl(5.05, 40, 0, -20, 0, (0, 1, 0)))
        arm = arm.cut(cyl(1.5, 16, 0, 0, -8))
        arm = arm.cut(cyl(2.55, 14, -A, lever_y-7, B, (0, 1, 0)))
        # Remove the space occupied by the 4 mm link at the rocker pin.
        arm = arm.cut(block(-35, lever_y, B, 25, 4.6, 23))
        add("Rocker_28_20", transform(clean(arm), angle), AL, "jaw")
        link_angle = degrees(asin((pin_tip_z-slide_z)/LINK))
        connecting = rotate_right(link_blank(LINK, 5.0, 4), link_angle).translate((0, lever_y, slide_z))
        add("Link_76_center_to_center", connecting if side == 1 else connecting.mirror("YZ"), AL, "link")
        if detailed:
            add("Pin_D5_crosshead", cyl(2.49, 11.2, 0, lever_y-5.6, slide_z, (0, 1, 0)),
                STEEL, "link", 2.0)
            link_pin = cyl(2.49, 11.2, -A, lever_y-5.6, B, (0, 1, 0))
            add("Pin_D5_rocker", transform(link_pin, angle), STEEL, "link", 1.8)
            add("Rocker_cross_pin_D3", transform(cyl(1.49, 13, z=-6.5), angle), STEEL, "jaw", .8)
        for narrow in (True, False):
            y, theta, inset = (-ROW_Y, angle+3, 4) if narrow else (ROW_Y, angle, 0)
            name = "Narrow" if narrow else "Wide"
            add(f"Fin_Ray_{name}", transform(digits[narrow], theta, y, inset), TPU, "finger",
                color=(.14, .58, .58) if narrow else (.16, .44, .62))
            add(f"Shoe_{name}", transform(shoe(narrow), theta, y, inset), PA, "jaw")
            if detailed:
                for x in (15, 27):
                    sign = -1 if narrow else 1
                    fastener = bolt_y(x, -sign*18, 1.9, 39, 1.50, 2.5, 1.7, sign)
                    nut = tube(2.9, 1.52, 2.5, x, sign*18, 1.9, (0, sign, 0))
                    add(f"M3_root_{name}_{x}", transform(fastener, theta, y, inset), STEEL, "jaw", 2.3)
                    add(f"M3_locknut_{name}_{x}", transform(nut, theta, y, inset), STEEL, "jaw", .4)
                shaft_pin = cyl(1.49, 12.6, inset, 0, -7.6)
                add(f"Shoe_cross_pin_{name}", transform(shaft_pin, theta, y, inset), STEEL, "jaw", .75)
    return pieces


def moving(angle, digits, detailed=True):
    return carriage(angle_pose(angle)[2], detailed) + jaws(angle, digits, detailed)


def bounds(shape):
    box = Bnd_Box()
    BRepBndLib.AddOptimal_s(shape.wrapped, box, False, False)
    return np.array(box.Get()).reshape(2, 3)


def intersections(first, second=None):
    pairs = combinations(first, 2) if second is None else ((a, b) for a in first for b in second)
    cache = {p.name: bounds(p.shape) for p in first+(second or [])}
    for a, b in pairs:
        ab, bb = cache[a.name], cache[b.name]
        if np.any(np.minimum(ab[1], bb[1])-np.maximum(ab[0], bb[0]) < .005):
            continue
        common = a.shape.intersect(b.shape).Volume()
        if common > .04:
            yield a.name, b.name, common


def write_csv(path, records):
    with path.open("w", newline="", encoding="utf-8-sig") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(records[0]))
        writer.writeheader()
        writer.writerows(records)


def export_assembly(parts, out, title):
    assembly = cq.Assembly(name=title)
    for item in parts:
        assembly.add(item.shape, name=item.name, color=cq.Color(*item.color))
    assembly.export(str(out))
    returned = cq.importers.importStep(str(out)).val()
    expected = sum(len(p.shape.Solids()) for p in parts)
    assert returned.isValid() and len(returned.Solids()) == expected, (title, len(returned.Solids()), expected)
    return expected


def contact_gap(digit, angle, pitch_z, w, h, lateral_shift):
    # Same lateral sweep used by the previous simulation, now from the CAD finger surface.
    vertices = np.array([tuple(p) for p in digit.tessellate(.15)[0]])
    points = rotate_right(
        cq.Compound.makeCompound([cq.Vertex.makeVertex(*p) for p in vertices]), angle)
    xz = np.array([tuple(p.Center()) for p in points.Vertices()])[:, (0, 2)] + (PIVOT_X, 0)
    profile = np.concatenate((xz, xz*(-1, 1)))
    center_z = pitch_z-h/2
    dz = profile[:, 1]-center_z
    near = dz-np.clip(dz, 0, 120)
    crossed = abs(near) <= h/2
    rx = w/2*np.sqrt(1-(near[crossed]/(h/2))**2)
    return float(np.min(abs(profile[crossed, 0]-lateral_shift)-rx))


def verify_stl(file):
    data = file.read_bytes()
    count, = unpack_from("<I", data, 80)
    assert len(data) == 84+50*count and count > 100
    edges = Counter()
    for record in iter_unpack("<12fH", data[84:]):
        pts = [tuple(record[i:i+3]) for i in (3, 6, 9)]
        for index in range(3):
            edges[tuple(sorted((pts[index], pts[(index+1) % 3])))] += 1
    assert set(edges.values()) == {2}, Counter(edges.values())
    return count


def assembly_parts(fixed, digits, angle):
    return fixed+moving(angle, digits)


def geometric_report(fixed, digits):
    all_parts = assembly_parts(fixed, digits, CLOSE)
    assert len({p.name for p in all_parts}) == len(all_parts)
    for p in all_parts:
        assert p.shape.isValid() and len(p.shape.Solids()) == 1, (p.name, len(p.shape.Solids()))
    mass = sum(p.mass for p in all_parts)+RESERVE
    cog_weighted = sum((p.mass*np.array(p.shape.Center().toTuple()) for p in all_parts), np.zeros(3))
    cog = (cog_weighted+RESERVE*np.array((0, 0, 68)))/mass
    result = {"mass_g": mass, "modeled_mass_g": mass-RESERVE, "contingency_g": RESERVE,
              "tool_cog_xyz_mm": list(cog), "mass_with_1p5kg_kg": mass/1000+1.5,
              "cog_with_1p5kg_xyz_mm_at_8_20_200": list((mass*cog+1500*np.array((8, 20, 200)))/(mass+1500)),
              "mass_by_group_g": {group: sum(p.mass for p in all_parts if p.group == group)
                                  for group in sorted({p.group for p in all_parts})},
              "travel_mm": angle_pose(OPEN)[2]-angle_pose(CLOSE)[2], "open_pin_z_mm": angle_pose(OPEN)[2],
              "close_pin_z_mm": angle_pose(CLOSE)[2], "hard_stop_travel_mm": STOP_BOTTOM-STOP_TOP,
              "empty_test_angle_deg": EMPTY_CLOSE, "empty_test_travel_mm": angle_pose(OPEN)[2]-angle_pose(EMPTY_CLOSE)[2],
              "minimum_empty_shim_mm": angle_pose(EMPTY_CLOSE)[2]-STOP_TOP,
              "thread_len_mm": END_THREAD-START_THREAD, "belt_center_mm": MOTOR_Y,
              "thread_turns": (angle_pose(OPEN)[2]-angle_pose(CLOSE)[2])/2}
    return result


def collision_audit(fixed, digits, angles, full=False):
    # A detailed audit includes modeled fasteners. The motion audit uses the
    # main geometry and leaves fasteners to the two full endpoint checks.
    results = []
    if full:
        results.extend(("static", *hit) for hit in intersections(fixed))
    for angle in angles:
        moving_parts = moving(angle, digits, detailed=full)
        results.extend((angle, *hit) for hit in intersections(moving_parts, fixed))
        results.extend((angle, *hit) for hit in intersections(moving_parts))
    return results


def verified_motion(fixed, digits):
    angles = [-22, -18, -14, -10, -6, -2, 2, 6, 10, 14, 18, 21, 24]
    static = list(intersections(fixed))
    assert not static, static
    tips = []
    for angle in angles:
        parts = moving(angle, digits, detailed=angle in (OPEN, EMPTY_CLOSE, CLOSE))
        hits = list(intersections(parts, fixed)) + list(intersections(parts))
        for first, second, volume in hits:
            if angle == CLOSE and {first, second} == {"Fin_Ray_Narrow_R", "Fin_Ray_Narrow_L"}:
                tips.append(volume)
            else:
                raise AssertionError((angle, first, second, volume))
        print(f"Checked jaw angle {angle:+g} degrees.", flush=True)
    return {"sampled_jaw_deg": angles, "rigid_interferences_over_0p04_mm3": 0,
            "unloaded_narrow_tip_overlap_at_24_deg_mm3": sum(tips)}


def output_files(out, fixed, digits, summary):
    out.mkdir(parents=True, exist_ok=True)
    custom = out / "Chi-tiet"
    custom.mkdir(exist_ok=True)
    counts = {}
    for angle, state in ((OPEN, "Mo"), (EMPTY_CLOSE, "Dong")):
        parts = assembly_parts(fixed, digits, angle)
        counts[state] = export_assembly(parts, out / f"Fin-Ray-UR3e-{state}.step", f"Fin_Ray_UR3e_{state}")
    summary["step_imported_solids"] = counts
    # Full-stroke reference keeps the load-bearing hardware and omits the contact-deformed TPU.
    export_assembly([p for p in assembly_parts(fixed, digits, CLOSE) if p.group != "finger"],
                    out / "Fin-Ray-UR3e-Het-hanh-trinh-co-cau.step", "Fin_Ray_UR3e_Mechanical_End")
    for narrow, label in ((False, "Hang-rong"), (True, "Hang-hep")):
        printable = digits[narrow].translate((0, 16, -7)).rotate((0, 0, 0), (0, 1, 1), 180)
        stl = custom / f"Ngon-{label}.stl"
        cq.exporters.export(printable, str(stl), tolerance=.06, angularTolerance=.11)
        cq.exporters.export(printable, str(stl.with_suffix(".step")))
        summary[f"triangles_{label}"] = verify_stl(stl)
        shoe_solid = shoe(narrow)
        cq.exporters.export(shoe_solid, str(custom / f"Ga-{label}.step"))
        printed_shoe = shoe_solid.rotate((0, 0, 0), (1, 0, 0), 90).translate((0, 0, 18))
        insert_stl = custom / f"Ga-{label}.stl"
        cq.exporters.export(printed_shoe, str(insert_stl), tolerance=.06, angularTolerance=.11)
        summary[f"triangles_mount_{label}"] = verify_stl(insert_stl)
    shim_height = angle_pose(EMPTY_CLOSE)[2]-STOP_TOP
    cq.exporters.export(tube(4.7, 3.07, shim_height), str(custom / "Dem-chan-dong-thu-khong-tai.step"))
    selected = {
        "Adapter_ISO9409_50_4_M6": "Mat-bich-UR3e",
        "Post_R": "Tru-mat-bich",
        "Cleat_Front_+22": "Ke-ma-khung",
        "Motor_and_guide_plate_4mm": "Tam-ga-motor",
        "Cheek_Front_2p6mm": "Ma-khung",
        "Axle_D10_7075_R": "Truc-ham",
        "Rocker_28_20_R": "Tay-don-phai",
        "Rocker_28_20_L": "Tay-don-trai",
        "Link_76_center_to_center_R": "Thanh-truyen-76",
        "Crosshead_split_pin_guided": "Con-truot",
        "Screw_bearing_cartridge": "Cum-ga-o-truc-vit",
        "Screw_TR8x2_smooth_journal_and_major_envelope": "Vit-me-TR8x2-hinh-bao",
        "Nut_TR8x2_11mm": "Dai-oc-TR8x2-hinh-bao",
        "Guide_stop_open_+24": "Chan-mo",
        "Guide_stop_close_+24": "Chan-dong",
    }
    local_shapes = {"Truc-ham": hinge_shaft(), "Thanh-truyen-76": link_blank(LINK, 5, 4),
                    "Con-truot": next(p.shape for p in carriage(0) if p.name == "Crosshead_split_pin_guided")}
    for p in assembly_parts(fixed, digits, 0):
        if p.name in selected:
            tag = selected[p.name]
            cq.exporters.export(local_shapes.get(tag, p.shape), str(custom / f"{tag}.step"))
    model = assembly_parts(fixed, digits, CLOSE)
    bom = [dict(component=p.name, assembly=p.group, material=p.material, quantity=1,
                solid_volume_mm3=round(p.shape.Volume(), 2), estimated_mass_g=round(p.mass, 3))
           for p in model]
    bom.append(dict(component="Wiring_switches_guard_small_fasteners_reserve", assembly="reserve",
                    material="mass allowance", quantity=1, solid_volume_mm3="", estimated_mass_g=RESERVE))
    write_csv(out / "Khoi-luong-BOM.csv", bom)
    sweep = []
    for a in np.linspace(OPEN, CLOSE, 93):
        px, pz, z = angle_pose(a)
        assert abs(hypot(px, pz-z)-LINK) < 1e-8
        sweep.append(dict(jaw_deg=a, narrow_row_deg=a+3, crosshead_z_mm=z, nut_top_z_mm=z+NUT_TOP,
                          nut_bottom_z_mm=z+NUT_BOTTOM, upper_thread_margin_mm=z+NUT_TOP-START_THREAD,
                          lower_thread_margin_mm=END_THREAD-z-NUT_BOTTOM,
                          upper_stop_margin_mm=z-STOP_TOP, lower_stop_margin_mm=STOP_BOTTOM-z))
    for member in ("upper_thread_margin_mm", "lower_thread_margin_mm", "upper_stop_margin_mm",
                   "lower_stop_margin_mm"):
        assert min(record[member] for record in sweep) > 2
    write_csv(out / "Hanh-trinh-vit-me.csv", sweep)
    summary["open_approach_gap_narrow_120x85_x8_mm"] = contact_gap(digits[True].translate((-4, 0, 0)),
                                                                 OPEN+3, 132, 120, 85, 8)
    summary["open_approach_gap_wide_170x110_x8_mm"] = contact_gap(digits[False], OPEN, 132, 170, 110, 8)
    summary["actual_tool_open_bounds_mm"] = bounds(cq.Compound.makeCompound(
        [p.shape for p in assembly_parts(fixed, digits, OPEN)])).tolist()
    empty_tips = [p.shape for p in moving(EMPTY_CLOSE, digits) if p.name.startswith("Fin_Ray_Narrow")]
    assert len(empty_tips) == 2
    summary["empty_close_narrow_tip_clearance_mm"] = empty_tips[0].distance(empty_tips[1])
    assert summary["empty_close_narrow_tip_clearance_mm"] > 1
    with (out / "Kiem-tra-CAD.json").open("w", encoding="utf-8") as stream:
        json.dump(summary, stream, ensure_ascii=False, indent=2)


def main(args):
    digits = fingers(args.source)
    fixed = adapter()+chassis()+drive()
    summary = geometric_report(fixed, digits)
    print(json.dumps(summary, indent=2), flush=True)
    if args.audit:
        hits = collision_audit(fixed, digits, (OPEN, 0, CLOSE), full=True)
        for angle, a, b, volume in sorted(hits, key=lambda hit: -hit[3]):
            print(f"{angle}: {a} <> {b}: {volume:.2f} mm3", flush=True)
    if args.verify_motion:
        summary["collision_audit"] = verified_motion(fixed, digits)
    if not args.check_only:
        assert summary["mass_g"] <= 800, summary["mass_g"]
        output_files(args.output, fixed, digits, summary)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=HERE)
    parser.add_argument("--source", type=Path, default=HERE.parent/"Fin-Ray-cong"/"Ngon-Fin-Ray-cong-110mm.step")
    parser.add_argument("--audit", action="store_true")
    parser.add_argument("--verify-motion", action="store_true")
    parser.add_argument("--check-only", action="store_true")
    main(parser.parse_args())
