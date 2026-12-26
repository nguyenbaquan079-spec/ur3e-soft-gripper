"""Render the gripper on the UR3e using meshes and frame data from ur_description."""

import argparse
from pathlib import Path

import collada
import numpy as np
import yaml
from PIL import Image, ImageDraw
from scipy.spatial.transform import Rotation
from vtkmodules.util.numpy_support import numpy_to_vtk, numpy_to_vtkIdTypeArray, vtk_to_numpy
from vtkmodules.vtkCommonCore import vtkPoints
from vtkmodules.vtkCommonDataModel import vtkCellArray, vtkPolyData
from vtkmodules.vtkCommonMath import vtkMatrix4x4
from vtkmodules.vtkFiltersCore import vtkPolyDataNormals
from vtkmodules.vtkFiltersSources import vtkCubeSource
from vtkmodules.vtkRenderingCore import (
    vtkActor, vtkLight, vtkPolyDataMapper, vtkRenderer, vtkRenderWindow, vtkWindowToImageFilter,
)

from dung_gripper import OUTPUT, build
from ve_phoi_canh import font, part_actor


OPENING_MM = 155
JOINTS_DEG = (0, -105, 100, -85, -90, 55)
LINKS = [
    ("base", "base"), ("shoulder", "shoulder"), ("upper_arm", "upperarm"),
    ("forearm", "forearm"), ("wrist_1", "wrist1"), ("wrist_2", "wrist2"), ("wrist_3", "wrist3"),
]
POSITION_KEYS = ("x", "y", "z")
ROTATION_KEYS = ("roll", "pitch", "yaw")


class URVisualLoader(yaml.SafeLoader):
    pass


URVisualLoader.add_constructor("!degrees", lambda loader, node: np.deg2rad(float(loader.construct_scalar(node))))


def transform(position, rpy):
    matrix = np.eye(4)
    matrix[:3, :3] = Rotation.from_euler("xyz", rpy).as_matrix()
    matrix[:3, 3] = position
    return matrix


def from_config(values):
    return transform([1000 * values[key] for key in POSITION_KEYS], [values[key] for key in ROTATION_KEYS])


def load_kinematics(assets):
    return yaml.safe_load((assets / "default_kinematics.yaml").read_text(encoding="utf-8"))["kinematics"]


def robot_frames(kinematics, joint_angles):
    world = np.eye(4)
    frames = {"base": world}
    for (name, _), yaw in zip(LINKS[1:], joint_angles):
        world = world @ from_config(kinematics[name]) @ transform((0, 0, 0), (0, 0, yaw))
        frames[name] = world
    wrist_flange = transform((0, 0, 0), (0, -np.pi / 2, -np.pi / 2))
    flange_tool = transform((0, 0, 0), (np.pi / 2, 0, np.pi / 2))
    return frames, world @ wrist_flange @ flange_tool


def set_robot_frames(actors_by_link, frames):
    for name, actors in actors_by_link.items():
        frame = vtk_matrix(frames[name])
        for actor in actors:
            actor.SetUserMatrix(frame)


def robot_geometry(assets):
    kinematics = load_kinematics(assets)
    visuals = yaml.load(
        (assets / "visual_parameters.yaml").read_text(encoding="utf-8"), Loader=URVisualLoader,
    )["mesh_files"]
    actors_by_link = {}
    for name, filename in LINKS:
        mesh_pose = from_config(visuals[name]["mesh_offset"])
        model = collada.Collada(str(assets / (filename + ".dae")))
        link_actors = []
        for geometry in model.scene.objects("geometry"):
            for primitive in geometry.primitives():
                if isinstance(primitive, collada.polylist.BoundPolylist):
                    primitive = primitive.triangleset()
                if not isinstance(primitive, collada.triangleset.BoundTriangleSet):
                    continue
                vertices = primitive.vertex * (1000 * model.assetInfo.unitmeter)
                vertices = vertices @ mesh_pose[:3, :3].T + mesh_pose[:3, 3]
                rgb = primitive.material.effect.diffuse[:3]
                link_actors.append(mesh_actor(vertices, primitive.vertex_index, tuple(c**0.48 for c in rgb)))
        actors_by_link[name] = link_actors
    frames, tool_pose = robot_frames(kinematics, np.deg2rad(JOINTS_DEG))
    set_robot_frames(actors_by_link, frames)
    return actors_by_link, tool_pose


def mesh_actor(vertices, indices, color):
    points = vtkPoints()
    points.SetData(numpy_to_vtk(np.ascontiguousarray(vertices), deep=True))
    cells = vtkCellArray()
    offsets = np.arange(0, 3 * (len(indices) + 1), 3, dtype=np.int64)
    cells.SetData(numpy_to_vtkIdTypeArray(offsets, deep=True),
                  numpy_to_vtkIdTypeArray(np.ascontiguousarray(indices.ravel(), dtype=np.int64), deep=True))
    mesh = vtkPolyData()
    mesh.SetPoints(points)
    mesh.SetPolys(cells)
    normals = vtkPolyDataNormals()
    normals.SetInputData(mesh)
    normals.SetFeatureAngle(35)
    mapper = vtkPolyDataMapper()
    mapper.SetInputConnection(normals.GetOutputPort())
    actor = vtkActor()
    actor.SetMapper(mapper)
    material = actor.GetProperty()
    material.SetColor(*color)
    material.SetAmbient(0.30)
    material.SetDiffuse(0.77)
    material.SetSpecular(0.27)
    material.SetSpecularPower(24)
    return actor


def vtk_matrix(transform_matrix):
    matrix = vtkMatrix4x4()
    for row in range(4):
        for col in range(4):
            matrix.SetElement(row, col, transform_matrix[row, col])
    return matrix


def ground():
    slab = vtkCubeSource()
    slab.SetCenter(-120, -55, -8)
    slab.SetXLength(630)
    slab.SetYLength(490)
    slab.SetZLength(16)
    mapper = vtkPolyDataMapper()
    mapper.SetInputConnection(slab.GetOutputPort())
    actor = vtkActor()
    actor.SetMapper(mapper)
    actor.GetProperty().SetColor(0.84, 0.88, 0.92)
    return actor


def render(actors, size, target, offset, scale, marker, show_ground):
    renderer = vtkRenderer()
    renderer.SetBackground(0.92, 0.95, 0.98)
    renderer.SetBackground2(0.98, 0.99, 1)
    renderer.GradientBackgroundOn()
    for actor in actors:
        renderer.AddActor(actor)
    if show_ground:
        renderer.AddActor(ground())
    for position, intensity in [((350, -610, 980), 0.76), ((-750, 0, 400), 0.35), ((150, 650, 290), 0.24)]:
        light = vtkLight()
        light.SetPosition(*position)
        light.SetFocalPoint(*target)
        light.SetIntensity(intensity)
        renderer.AddLight(light)
    camera = renderer.GetActiveCamera()
    camera.SetFocalPoint(*target)
    camera.SetPosition(*(target + offset))
    camera.SetViewUp(0, 0, 1)
    camera.ParallelProjectionOn()
    camera.SetParallelScale(scale)
    renderer.ResetCameraClippingRange()
    window = vtkRenderWindow()
    window.SetOffScreenRendering(1)
    window.SetSize(*size)
    window.AddRenderer(renderer)
    window.Render()
    renderer.SetWorldPoint(*marker, 1)
    renderer.WorldToDisplay()
    x, y, _ = renderer.GetDisplayPoint()
    capture = vtkWindowToImageFilter()
    capture.SetInput(window)
    capture.Update()
    pixels = vtk_to_numpy(capture.GetOutput().GetPointData().GetScalars())
    view = Image.fromarray(np.flipud(pixels.reshape(size[1], size[0], 3)).copy())
    window.Finalize()
    return view, (round(x), round(size[1] - y))


def draw_image(asset_root):
    actors_by_link, tool_pose = robot_geometry(asset_root)
    robot_actors = [actor for group in actors_by_link.values() for actor in group]
    gripper_actors = []
    assert np.allclose(tool_pose[:3, 2], (0, 0, -1))
    for part in build(OPENING_MM):
        actor = part_actor(part)
        actor.SetUserMatrix(vtk_matrix(tool_pose))
        gripper_actors.append(actor)
    flange = tool_pose[:3, 3]
    close_camera = np.array((480, -730, 85))
    radial = close_camera.copy()
    radial[2] = 0
    visible_adapter = flange + radial / np.linalg.norm(radial) * 31.5 + (0, 0, -4)
    main_view, _ = render(
        robot_actors + gripper_actors, (1010, 800), np.array((-115, -60, 225)), np.array((520, -1020, 450)), 282,
        flange, True,
    )
    detail, detail_point = render(
        actors_by_link["wrist_1"] + actors_by_link["wrist_2"] + actors_by_link["wrist_3"] + gripper_actors,
        (586, 600), flange + (0, 0, -36), close_camera, 157, visible_adapter, False,
    )
    canvas = Image.new("RGB", (1720, 1070), "#ffffff")
    draw = ImageDraw.Draw(canvas)
    title = font("segoeuib.ttf", 52)
    heading = font("segoeuib.ttf", 26)
    body = font("segoeui.ttf", 23)
    ink, secondary, blue = "#13263a", "#43576d", "#17627a"
    draw.text((42, 27), "Gripper hai hàm lắp trên UR3e", ink, font=title)
    draw.text((44, 99), "Phối cảnh lắp ráp từ mô hình 3D  ·  Khe mở 155 mm", secondary, font=body)
    draw.text((44, 155), "Toàn bộ cụm robot", ink, font=heading)
    draw.text((1090, 155), "Chi tiết cổ tay", ink, font=heading)
    canvas.paste(main_view, (44, 201))
    canvas.paste(detail, (1090, 201))

    px, py = (1090 + detail_point[0], 201 + detail_point[1])
    draw.line((px, py, 1135, py), fill=blue, width=3)
    draw.line((1135, py, 1135, 786), fill=blue, width=3)
    draw.ellipse((px - 7, py - 7, px + 7, py + 7), fill=blue, outline="#ffffff", width=2)
    draw.text((1090, 825), "Adapter tại tâm mặt bích UR3e", ink, font=heading)
    draw.text((1091, 868), "ISO 9409-1-50-4-M6", secondary, font=body)
    draw.text((1091, 916), "Ngón TPU", "#277887", font=body)
    draw.text((1230, 916), "Đệm silicone", "#a75812", font=body)
    draw.text((45, 1020), "Mô hình UR3e từ Universal Robots ROS 2 Description", secondary, font=body)
    canvas.save(OUTPUT / "Phoi-canh-Gripper-lap-UR3e.png")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("assets", type=Path, help="Directory with the seven UR3e visual DAE files and two YAML files")
    draw_image(parser.parse_args().assets)
