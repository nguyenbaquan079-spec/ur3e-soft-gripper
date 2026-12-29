"""Render the actual solids with the UR3e visualization meshes from ur_description."""

import argparse
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw
from vtkmodules.util.numpy_support import vtk_to_numpy
from vtkmodules.vtkRenderingCore import vtkLight, vtkRenderer, vtkRenderWindow, vtkWindowToImageFilter

from dung_cum_fin_ray import (
    EMPTY_CLOSE, HERE, OPEN, adapter, assembly_parts, chassis, drive, fingers, geometric_report,
)
from ve_lap_ur3e import mesh_actor, robot_geometry, vtk_matrix
from ve_phoi_canh import font


def cad_actor(item):
    vertices, triangles = item.shape.tessellate(.16, .20)
    points = np.array([p.toTuple() for p in vertices])
    return mesh_actor(points, np.array(triangles), item.color)


def wrist_assets(assets):
    by_link, tool_pose = robot_geometry(assets)
    result = []
    for link in ("wrist_1", "wrist_2", "wrist_3"):
        for actor in by_link[link]:
            source_pose = actor.GetUserMatrix()
            pose = np.array([[source_pose.GetElement(i, j) for j in range(4)] for i in range(4)])
            actor.SetUserMatrix(vtk_matrix(np.linalg.solve(tool_pose, pose)))
            result.append(actor)
    return result


def view(actors, size, target, position, scale):
    renderer = vtkRenderer()
    renderer.SetBackground(.925, .949, .961)
    renderer.SetBackground2(.982, .988, .990)
    renderer.GradientBackgroundOn()
    for actor in actors:
        renderer.AddActor(actor)
    for location, intensity in (((320, -320, -320), .78), ((-450, -30, -130), .28),
                                ((-100, 300, 40), .35)):
        light = vtkLight()
        light.SetPosition(*location)
        light.SetFocalPoint(*target)
        light.SetIntensity(intensity)
        renderer.AddLight(light)
    camera = renderer.GetActiveCamera()
    camera.SetPosition(*position)
    camera.SetFocalPoint(*target)
    camera.SetViewUp(0, 0, -1)
    camera.ParallelProjectionOn()
    camera.SetParallelScale(scale)
    renderer.ResetCameraClippingRange()
    window = vtkRenderWindow()
    window.SetOffScreenRendering(1)
    window.SetSize(*size)
    window.SetMultiSamples(8)
    window.AddRenderer(renderer)
    window.Render()
    capture = vtkWindowToImageFilter()
    capture.SetInput(window)
    capture.Update()
    data = vtk_to_numpy(capture.GetOutput().GetPointData().GetScalars())
    image = Image.fromarray(np.flipud(data.reshape(size[1], size[0], 3)).copy())
    window.Finalize()
    return image


def render(args):
    parts = adapter()+chassis()+drive()
    digits = fingers(HERE.parent/"Fin-Ray-cong"/"Ngon-Fin-Ray-cong-110mm.step")
    stats = geometric_report(parts, digits)
    overview = view(wrist_assets(args.ur_meshes) + [cad_actor(p) for p in assembly_parts(parts, digits, OPEN)],
                    (810, 800), (0, -9, 50), (300, -490, 32), 222)
    closed = view([cad_actor(p) for p in assembly_parts(parts, digits, EMPTY_CLOSE)],
                  (650, 800), (0, 2, 108), (245, 510, 20), 148)
    canvas = Image.new("RGB", (1570, 1060), "#f7fafb")
    canvas.paste(overview, (49, 175))
    canvas.paste(closed, (872, 175))
    draw = ImageDraw.Draw(canvas)
    ink, muted, green = "#143541", "#4c6570", "#157870"
    draw.text((53, 43), "Gripper Fin Ray cho UR3e", font=font("segoeuib.ttf", 56), fill=ink)
    text = (f"{stats['mass_g']:.1f} g cả cụm".replace(".", ",")
            + "  ·  Vít me TR8×2  ·  Hai hàm quay và bốn ngón TPU")
    draw.text((56, 116), text, font=font("segoeui.ttf", 25), fill=muted)
    draw.text((69, 194), "Mở −22° · lắp ở cổ tay UR3e", font=font("segoeuib.ttf", 25), fill=ink)
    draw.text((895, 194), "Đóng thử không tải +21°", font=font("segoeuib.ttf", 25), fill=ink)
    draw.text((56, 1000), "Hàng hẹp có mũi cong và sống lưng gia cường", font=font("segoeui.ttf", 24), fill=green)
    draw.text((925, 1000), "Hành trình cơ cấu đến +24° · 37,82 mm", font=font("segoeui.ttf", 24), fill=green)
    canvas.save(args.output)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("ur_meshes", type=Path)
    cli.add_argument("output", type=Path)
    render(cli.parse_args())
