"""Render a kinematic UR3e approach, grasp and lift with an illustrative chicken mesh."""

import argparse
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
from imageio_ffmpeg import write_frames
from PIL import Image, ImageDraw
from scipy.optimize import least_squares
from scipy.spatial.transform import Rotation
from vtkmodules.util.numpy_support import numpy_to_vtk, vtk_to_numpy
from vtkmodules.vtkCommonDataModel import vtkImageData
from vtkmodules.vtkFiltersCore import vtkFlyingEdges3D, vtkPolyDataNormals
from vtkmodules.vtkRenderingCore import (
    vtkActor, vtkLight, vtkPolyDataMapper, vtkRenderer, vtkRenderWindow, vtkWindowToImageFilter,
)

from dung_gripper import OPEN_MAX, OUTPUT, build
from ve_chuyen_dong import MOVING_PART_NAMES
from ve_lap_ur3e import (
    JOINTS_DEG, ground, load_kinematics, robot_frames, robot_geometry, set_robot_frames, transform, vtk_matrix,
)
from ve_phoi_canh import font, part_actor


SIZE = (1280, 720)
FPS = 30
DURATION = 9
LIFT_MM = 115
MASS_KG = 1.5
VIDEO_NAME = "Mo-phong-UR3e-gap-ga-1p5kg.mp4"


def ease(x):
    return x * x * (3 - 2 * x)


def cycle(time, start_z, grasp_z, grip_gap):
    if time < 0.6:
        return start_z, OPEN_MAX, 0, "1. Tiếp cận từ trên"
    if time < 3.2:
        descent = ease((time - 0.6) / 2.6)
        return start_z + (grasp_z - start_z) * descent, OPEN_MAX, 0, "1. Hạ cổ tay"
    if time < 5:
        closure = ease((time - 3.2) / 1.8)
        return grasp_z, OPEN_MAX + (grip_gap - OPEN_MAX) * closure, 0, "2. Khép hai hàm"
    lift = LIFT_MM * ease(min((time - 5) / 2.7, 1))
    state = "3. Nâng mẫu" if time < 7.7 else "3. Giữ mẫu trên cao"
    return grasp_z + lift, grip_gap, lift, state


def ellipsoid_sdf(x, y, z, center, radii, yaw=0):
    x, y, z = x - center[0], y - center[1], z - center[2]
    s, c = np.sin(yaw), np.cos(yaw)
    local_x, local_y = c * x + s * y, -s * x + c * y
    radial = np.sqrt((local_x / radii[0])**2 + (local_y / radii[1])**2 + (z / radii[2])**2)
    return (radial - 1) * min(radii)


def smooth_union(first, second, radius):
    blend = np.maximum(radius - np.abs(first - second), 0) / radius
    return np.minimum(first, second) - blend**2 * radius / 4


def chicken_model():
    spacing = 2.5
    x_line = np.arange(-95, 96, spacing)
    y_line = np.arange(-145, 141, spacing)
    z_line = np.arange(-6, 114, spacing)
    xyz = np.meshgrid(x_line, y_line, z_line, indexing="ij", sparse=True)
    field = ellipsoid_sdf(*xyz, (0, -8, 46), (68, 91, 46))
    field = smooth_union(field, ellipsoid_sdf(*xyz, (0, -75, 50), (43, 42, 32)), 13)
    for side in (-1, 1):
        field = smooth_union(field, ellipsoid_sdf(*xyz, (side * 46, 42, 36), (29, 49, 31), side * -0.18), 10)
        field = smooth_union(field, ellipsoid_sdf(*xyz, (side * 39, 91, 32), (15, 43, 16), side * -0.19), 7)
        field = smooth_union(field, ellipsoid_sdf(*xyz, (side * 45, 124, 30), (10, 12, 10)), 7)
        field = smooth_union(field, ellipsoid_sdf(*xyz, (side * 55, -32, 48), (18, 48, 19), side * -0.20), 7)

    image = vtkImageData()
    image.SetDimensions(*field.shape)
    image.SetOrigin(x_line[0], y_line[0], z_line[0])
    image.SetSpacing(spacing, spacing, spacing)
    image.GetPointData().SetScalars(numpy_to_vtk(field.ravel(order="F"), deep=True))
    contour = vtkFlyingEdges3D()
    contour.SetInputData(image)
    contour.SetValue(0, 0)
    contour.ComputeNormalsOff()
    normals = vtkPolyDataNormals()
    normals.SetInputConnection(contour.GetOutputPort())
    normals.Update()
    mesh = normals.GetOutput()
    vertices = vtk_to_numpy(mesh.GetPoints().GetData())
    floor_z = vertices[:, 2].min()
    # Measure width within the 48 mm pad span, near the equator of the torso.
    band = (np.abs(vertices[:, 1]) <= 24) & (vertices[:, 2] >= 41) & (vertices[:, 2] <= 51)
    contact_gap = 2 * np.abs(vertices[band, 0]).max()
    assert 100 < contact_gap < OPEN_MAX
    # The closest segment of each pad spans 114–124 mm below the flange.
    grasp_flange_z = float(46 - floor_z + 119)
    mapper = vtkPolyDataMapper()
    mapper.SetInputConnection(normals.GetOutputPort())
    mapper.ScalarVisibilityOff()
    actor = vtkActor()
    actor.SetMapper(mapper)
    material = actor.GetProperty()
    material.SetColor(0.87, 0.58, 0.48)
    material.SetAmbient(0.28)
    material.SetSpecular(0.27)
    material.SetSpecularPower(25)
    return actor, float(floor_z), float(contact_gap), grasp_flange_z


def solve_pose(kinematics, initial_joints, target):
    def residual(joints):
        _, pose = robot_frames(kinematics, joints)
        angular_error = Rotation.from_matrix(target[:3, :3].T @ pose[:3, :3]).as_rotvec()
        return np.concatenate((pose[:3, 3] - target[:3, 3], 150 * angular_error))

    result = least_squares(residual, initial_joints, xtol=1e-9, ftol=1e-9, gtol=1e-9)
    if np.linalg.norm(result.fun) > 0.05:
        raise RuntimeError(f"Cannot reach Cartesian position {target[:3, 3]} mm with fixed orientation.")
    return result.x


def view(window, actors, viewport, target, offset, scale):
    renderer = vtkRenderer()
    renderer.SetViewport(*viewport)
    renderer.SetBackground(0.92, 0.95, 0.98)
    renderer.SetBackground2(0.99, 0.99, 1)
    renderer.GradientBackgroundOn()
    for actor in actors:
        renderer.AddActor(actor)
    for location, intensity in [((350, -610, 980), 0.78), ((-750, 0, 400), 0.38), ((150, 650, 290), 0.24)]:
        light = vtkLight()
        light.SetPosition(*location)
        light.SetFocalPoint(*target)
        light.SetIntensity(intensity)
        renderer.AddLight(light)
    camera = renderer.GetActiveCamera()
    camera.SetFocalPoint(*target)
    camera.SetPosition(*(target + offset))
    camera.SetViewUp(0, 0, 1)
    camera.ParallelProjectionOn()
    camera.SetParallelScale(scale)
    camera.SetClippingRange(100, 2800)
    window.AddRenderer(renderer)


def make_video(assets):
    kinematics = load_kinematics(assets)
    joints = np.deg2rad(JOINTS_DEG)
    _, start_tool = robot_frames(kinematics, joints)
    assert np.allclose(start_tool[:3, 2], (0, 0, -1))
    robot_actors, _ = robot_geometry(assets)
    gripper_actors = [(part_actor(part), part.name) for part in build(OPEN_MAX)]
    chicken, floor_z, grip_gap, grasp_z = chicken_model()
    sample_angle = np.arctan2(start_tool[1, 0], start_tool[0, 0])
    sample_x, sample_y = start_tool[:2, 3]
    start_z = start_tool[2, 3]

    window = vtkRenderWindow()
    window.SetOffScreenRendering(1)
    window.SetSize(*SIZE)
    floor = ground()
    tools = [actor for actor, _ in gripper_actors] + [chicken, floor]
    view(window, [actor for group in robot_actors.values() for actor in group] + tools,
         (0.025, 0.17, 0.555, 0.80), np.array((-126, -65, 227)), np.array((500, -1000, 350)), 285)
    detail_parts = robot_actors["wrist_1"] + robot_actors["wrist_2"] + robot_actors["wrist_3"]
    view(window, detail_parts + tools, (0.575, 0.17, 0.975, 0.80),
         np.array((sample_x, sample_y, 156)), np.array((-620, 770, 310)), 195)
    capture = vtkWindowToImageFilter()
    capture.SetInput(window)

    title_font = font("segoeuib.ttf", 39)
    info_font = font("segoeui.ttf", 22)
    stage_font = font("segoeuib.ttf", 25)
    label_font = font("segoeuib.ttf", 20)
    white, ink, muted, accent = "#ffffff", "#13263a", "#4a5970", "#17627a"

    with TemporaryDirectory(prefix="ur3e-grasp-") as temp:
        video_path = Path(temp) / VIDEO_NAME
        writer = write_frames(str(video_path), SIZE, fps=FPS, codec="libx264", quality=8,
                              output_params=["-movflags", "+faststart"])
        try:
            writer.send(None)
            previous_z = None
            camera_pose = start_tool.copy()
            for frame_id in range(DURATION * FPS):
                tool_z, gap, sample_lift, state = cycle(frame_id / FPS, start_z, grasp_z, grip_gap)
                if previous_z != tool_z:
                    camera_pose[2, 3] = tool_z
                    joints = solve_pose(kinematics, joints, camera_pose)
                    frames, tool_pose = robot_frames(kinematics, joints)
                    set_robot_frames(robot_actors, frames)
                    previous_z = tool_z
                tool_matrix = vtk_matrix(tool_pose)
                for actor, name in gripper_actors:
                    if name.startswith(MOVING_PART_NAMES):
                        side = 1 if name.endswith("_R") else -1
                        # The jaw offset is in the tool frame.
                        jaw_pose = tool_pose @ transform((side * (gap - OPEN_MAX) / 2, 0, 0), (0, 0, 0))
                        actor.SetUserMatrix(vtk_matrix(jaw_pose))
                    else:
                        actor.SetUserMatrix(tool_matrix)
                sample_pose = transform((sample_x, sample_y, sample_lift - floor_z), (0, 0, sample_angle))
                chicken.SetUserMatrix(vtk_matrix(sample_pose))
                window.Render()
                capture.Modified()
                capture.Update()
                pixels = vtk_to_numpy(capture.GetOutput().GetPointData().GetScalars())
                image = Image.fromarray(np.flipud(pixels.reshape(SIZE[1], SIZE[0], 3)).copy())
                draw = ImageDraw.Draw(image)
                draw.rectangle((0, 0, SIZE[0], 143), fill=white)
                draw.rectangle((0, 598, SIZE[0], SIZE[1]), fill=white)
                draw.rectangle((0, 144, 31, 597), fill=white)
                draw.rectangle((710, 144, 735, 597), fill=white)
                draw.rectangle((1248, 144, SIZE[0], 597), fill=white)
                draw.text((32, 17), "UR3e gắp và nâng mẫu gà", ink, font=title_font)
                draw.text((33, 75), "Mẫu danh nghĩa 1,5 kg  ·  Gripper mềm hai hàm", muted, font=info_font)
                draw.text((32, 116), "Toàn cảnh tay máy", ink, font=label_font)
                draw.text((736, 116), "Cận cảnh vùng gắp", ink, font=label_font)
                draw.text((32, 613), state, accent, font=stage_font)
                draw.text((478, 620), f"Khe kẹp {gap:.0f} mm  ·  Độ nâng mẫu {sample_lift:.0f} mm", ink, font=info_font)
                draw.text((32, 674), "Mô phỏng động học minh họa  ·  Mẫu đi cùng hàm sau khi kẹp", muted, font=info_font)
                writer.send(image.tobytes())
        finally:
            writer.close()
            window.Finalize()
        video_path.replace(OUTPUT / VIDEO_NAME)
    print(f"{DURATION}s, {FPS} fps, sample {MASS_KG} kg nominal, gap {grip_gap:.1f} mm, lift {LIFT_MM} mm")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("assets", type=Path)
    make_video(parser.parse_args().assets)
