"""Render two views of the preliminary CAD assembly."""

import os

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from vtkmodules.util.numpy_support import vtk_to_numpy
from vtkmodules.vtkCommonCore import vtkPoints
from vtkmodules.vtkCommonDataModel import vtkCellArray, vtkPolyData
from vtkmodules.vtkRenderingCore import (
    vtkActor,
    vtkPolyDataMapper,
    vtkRenderer,
    vtkRenderWindow,
    vtkWindowToImageFilter,
)
import vtkmodules.vtkRenderingOpenGL2  # Registers the rendering backend

from dung_gripper import OPEN_MAX, OPEN_MIN, OUTPUT, build


def render(opening, size):
    renderer = vtkRenderer()
    renderer.SetBackground(0.94, 0.96, 0.98)
    for item in build(opening):
        vertices, triangles = item.solid.tessellate(0.08)
        points = vtkPoints()
        for vertex in vertices:
            points.InsertNextPoint(*vertex.toTuple())
        faces = vtkCellArray()
        for indices in triangles:
            faces.InsertNextCell(3)
            for index in indices:
                faces.InsertCellPoint(index)
        mesh = vtkPolyData()
        mesh.SetPoints(points)
        mesh.SetPolys(faces)
        mapper = vtkPolyDataMapper()
        mapper.SetInputData(mesh)
        actor = vtkActor()
        actor.SetMapper(mapper)
        actor.GetProperty().SetColor(item.color)
        actor.GetProperty().SetInterpolationToFlat()
        renderer.AddActor(actor)
    window = vtkRenderWindow()
    window.SetOffScreenRendering(1)
    window.SetSize(*size)
    window.AddRenderer(renderer)
    camera = renderer.GetActiveCamera()
    camera.SetFocalPoint(0, 0, 57)
    camera.SetPosition(280, -740, -350)
    camera.SetViewUp(0, 0, -1)
    camera.ParallelProjectionOn()
    camera.SetParallelScale(101)
    renderer.ResetCameraClippingRange()
    window.Render()
    capture = vtkWindowToImageFilter()
    capture.SetInput(window)
    capture.Update()
    pixels = vtk_to_numpy(capture.GetOutput().GetPointData().GetScalars())
    result = Image.fromarray(np.flipud(pixels.reshape(size[1], size[0], 3)).copy())
    window.Finalize()
    return result


def font(name, size):
    return ImageFont.truetype(os.path.join(os.environ["WINDIR"], "Fonts", name), size)


def make_preview():
    canvas = Image.new("RGB", (1440, 640), "#ffffff")
    draw = ImageDraw.Draw(canvas)
    draw.text((54, 34), "Gripper mềm hai hàm cho UR3e", "#13263a", font=font("segoeuib.ttf", 43))
    draw.text((55, 94), "Cụm CAD sơ bộ  ·  ISO 9409-1-50-4-M6  ·  Hai hàm dịch chuyển đối xứng",
              "#4a5970", font=font("segoeui.ttf", 24))
    for x, opening in [(54, OPEN_MIN), (738, OPEN_MAX)]:
        canvas.paste(render(opening, (648, 360)), (x, 150))
        draw.text((x + 18, 530), f"Độ mở {opening} mm", "#13263a", font=font("segoeuib.ttf", 26))
    draw.text((54, 595), "Xanh: ngón TPU     Cam: đệm silicone     Độ mở đo giữa hai mặt đệm gần nhau nhất",
              "#4a5970", font=font("segoeui.ttf", 21))
    canvas.save(OUTPUT / "Phoi-canh-UR3e.png")


if __name__ == "__main__":
    make_preview()
