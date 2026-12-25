"""Animate the CAD assembly as the jaws close and open. Requires imageio-ffmpeg."""

from math import cos, pi
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
from imageio_ffmpeg import write_frames
from PIL import Image, ImageDraw
from vtkmodules.util.numpy_support import vtk_to_numpy
from vtkmodules.vtkRenderingCore import vtkRenderer, vtkRenderWindow, vtkWindowToImageFilter

from dung_gripper import OPEN_MAX, OPEN_MIN, OUTPUT, build
from ve_phoi_canh import font, part_actor


FPS = 30
DURATION = 8
SIZE = (1280, 720)
VIEW_SIZE = (592, 416)
VIEW_SCALE = 105
FOCUS_Z = 64
MOVING_PART_NAMES = (
    "Carriage_", "Load_sensor_envelope_", "Fin_finger_", "Replaceable_pad_",
    "Lead_nut_", "Guide_bushing_",
)
VIDEO_NAME = "Mo-phong-chuyen-dong-gripper-UR3e.mp4"


def pose(time):
    if time < 1:
        return OPEN_MAX, "Mở hoàn toàn"
    if time < 3.4:
        progress = (time - 1) / 2.4
        return OPEN_MIN + (OPEN_MAX - OPEN_MIN) * (1 + cos(progress * pi)) / 2, "Đang đóng hai hàm"
    if time < 4.6:
        return OPEN_MIN, "Khe mở nhỏ nhất"
    if time < 7:
        progress = (time - 4.6) / 2.4
        return OPEN_MIN + (OPEN_MAX - OPEN_MIN) * (1 - cos(progress * pi)) / 2, "Đang mở hai hàm"
    return OPEN_MAX, "Mở hoàn toàn"


class CadView:
    def __init__(self, parts, camera_position):
        renderer = vtkRenderer()
        renderer.SetBackground(0.94, 0.96, 0.98)
        self.jaws = []
        for part in parts:
            actor = part_actor(part)
            renderer.AddActor(actor)
            if part.name.startswith(MOVING_PART_NAMES):
                side = 1 if part.name.endswith("_R") else -1
                self.jaws.append((actor, side))

        self.window = vtkRenderWindow()
        self.window.SetOffScreenRendering(1)
        self.window.SetSize(*VIEW_SIZE)
        self.window.AddRenderer(renderer)
        camera = renderer.GetActiveCamera()
        camera.SetFocalPoint(0, 0, FOCUS_Z)
        camera.SetPosition(*camera_position)
        camera.SetViewUp(0, 0, -1)
        camera.ParallelProjectionOn()
        camera.SetParallelScale(VIEW_SCALE)
        renderer.ResetCameraClippingRange()
        self.capture = vtkWindowToImageFilter()
        self.capture.SetInput(self.window)

    def frame(self, opening):
        for actor, side in self.jaws:
            actor.SetPosition(side * (opening - OPEN_MAX) / 2, 0, 0)
        self.window.Render()
        self.capture.Modified()
        self.capture.Update()
        pixels = vtk_to_numpy(self.capture.GetOutput().GetPointData().GetScalars())
        return Image.fromarray(np.flipud(pixels.reshape(VIEW_SIZE[1], VIEW_SIZE[0], 3)).copy())


def make_background():
    frame = Image.new("RGB", SIZE, "#ffffff")
    draw = ImageDraw.Draw(frame)
    title_font = font("segoeuib.ttf", 42)
    label_font = font("segoeuib.ttf", 24)
    copy_font = font("segoeui.ttf", 22)
    draw.text((36, 27), "Chuyển động gripper UR3e", "#13263a", font=title_font)
    draw.text((37, 89), "Hai hàm trượt đối xứng  ·  Hành trình 55 mm mỗi hàm", "#4a5970", font=copy_font)
    draw.text((36, 143), "Chính diện", "#13263a", font=label_font)
    draw.text((652, 143), "Phối cảnh", "#13263a", font=label_font)
    draw.text((37, 670), "Mô phỏng động học từ CAD  ·  Chuyển động minh họa", "#4a5970", font=copy_font)
    return frame


def draw_opening(draw, opening, state, opening_font, state_font):
    pixels_per_mm = VIEW_SIZE[1] / (2 * VIEW_SCALE)
    center_x = 36 + VIEW_SIZE[0] / 2
    x1 = round(center_x - opening * pixels_per_mm / 2)
    x2 = round(center_x + opening * pixels_per_mm / 2)
    y = 570
    color = "#17627a"
    draw.line((x1, 526, x1, y + 7), fill=color, width=2)
    draw.line((x2, 526, x2, y + 7), fill=color, width=2)
    draw.line((x1, y, x2, y), fill=color, width=2)
    draw.polygon([(x1, y), (x1 + 10, y - 4), (x1 + 10, y + 4)], fill=color)
    draw.polygon([(x2, y), (x2 - 10, y - 4), (x2 - 10, y + 4)], fill=color)
    gap_text = f"Độ mở {opening:.0f} mm"
    draw.text((36, 607), gap_text, "#13263a", font=opening_font)
    draw.text((652, 617), state, color, font=state_font)


def make_video():
    parts = build(OPEN_MAX)
    front = CadView(parts, (0, -740, FOCUS_Z))
    perspective = CadView(parts, (280, -740, -350))
    background = make_background()
    opening_font = font("segoeuib.ttf", 33)
    state_font = font("segoeuib.ttf", 23)
    with TemporaryDirectory(prefix="ur3e-video-") as temp:
        temp_video = Path(temp) / VIDEO_NAME
        writer = write_frames(
            str(temp_video), SIZE, fps=FPS, codec="libx264", quality=8,
            macro_block_size=2, output_params=["-movflags", "+faststart"],
        )
        try:
            writer.send(None)
            for frame_number in range(DURATION * FPS):
                opening, state = pose(frame_number / FPS)
                frame = background.copy()
                frame.paste(front.frame(opening), (36, 180))
                frame.paste(perspective.frame(opening), (652, 180))
                draw_opening(ImageDraw.Draw(frame), opening, state, opening_font, state_font)
                writer.send(frame.tobytes())
        finally:
            writer.close()
            front.window.Finalize()
            perspective.window.Finalize()
        temp_video.replace(OUTPUT / VIDEO_NAME)


if __name__ == "__main__":
    make_video()
