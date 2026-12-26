"""Render the point-to-point wiring diagram documented in DIEN-GRIPPER.md."""

from PIL import Image, ImageDraw, ImageFont
from pathlib import Path
import os


SIZE = (1880, 1510)
BG, WHITE, INK, MUTED = "#edf2f7", "#ffffff", "#142e48", "#405971"
POWER, SIGNAL, UR = "#bb3b43", "#137776", "#6d529d"
WINDOWS_FONTS = Path(os.environ["WINDIR"]) / "Fonts"


def font(size, bold=False):
    return ImageFont.truetype(str(WINDOWS_FONTS / ("segoeuib.ttf" if bold else "segoeui.ttf")), size)


def make_diagram():
    image = Image.new("RGB", SIZE, BG)
    draw = ImageDraw.Draw(image)

    def label(x, y, text, size=24, color=INK, bold=False):
        draw.text((x, y), text, fill=color, font=font(size, bold))

    def rectangle(x, y, w, h, fill=WHITE, outline=None):
        draw.rounded_rectangle((x, y, x + w, y + h), radius=15, fill=fill, outline=outline, width=2)

    def line(points, color):
        draw.line(points, fill=color, width=5, joint="curve")

    def arrow(x1, y, x2, color):
        line(((x1, y), (x2, y)), color)
        direction = 1 if x2 > x1 else -1
        draw.polygon(((x2, y), (x2 - direction * 13, y - 7), (x2 - direction * 13, y + 7)), fill=color)

    def point(x, y, color):
        draw.ellipse((x - 5, y - 5, x + 5, y + 5), fill=color)

    def list_text(x, y, rows, step=31, size=22):
        for index, text in enumerate(rows):
            label(x, y + step * index, text, size, MUTED)

    label(52, 28, "Đấu nối UR3e và gripper hai hàm", 49, bold=True)
    label(54, 93, "Pololu #4845   ·   Nguồn motor 12 V   ·   Điều khiển lực qua hai load cell", 27, MUTED)

    rectangle(48, 151, 1784, 523)
    label(74, 165, "Nguồn và điều khiển cục bộ", 32, bold=True)

    # One fused 12 V branch feeds both VIN terminals. The return is drawn below.
    line(((333, 311), (380, 311), (380, 218), (1590, 218), (1590, 252)), POWER)
    arrow(380, 311, 440, POWER)
    point(380, 311, POWER)
    label(801, 188, "+12 V sau cầu chì, cấp song song 2 chân VIN", 21, POWER)
    line(((193, 410), (193, 456), (1590, 456), (1590, 410)), SIGNAL)
    line(((609, 410), (609, 456)), SIGNAL)
    point(609, 456, SIGNAL)
    label(652, 424, "GND_G chung cho driver, Nano, encoder và HX711", 21, SIGNAL)

    for x, width, title, rows in [
        (72, 261, "Nguồn DC", ["12 V / 3 A", "Cầu chì nhánh 2 A chậm", "Âm nguồn → GND_G"]),
        (440, 338, "DRV8874 #4035", ["VIN 12 V  ·  GND_G", "470 µF/35 V tại VIN–GND", "PMODE nối GND_G"]),
        (890, 350, "Pololu #4845", ["OUT1 → đỏ motor", "OUT2 → đen motor", "Encoder 5 V / GND_G"]),
        (1362, 440, "Arduino Nano Every", ["VIN 12 V  ·  GND_G", "5 V cấp encoder và HX711", "D2 ← A vàng  ·  D3 ← B trắng"]),
    ]:
        rectangle(x, 252, width, 158, "#f3f7fb", "#cad8e5")
        label(x + 16, 265, title, 26, bold=True)
        list_text(x + 16, 307, rows, step=29, size=21)
    arrow(778, 320, 890, POWER)
    label(793, 285, "Motor", 20, POWER)
    arrow(1240, 370, 1362, SIGNAL)
    label(1255, 334, "A / B", 20, SIGNAL)

    rectangle(72, 486, 1730, 159, "#eaf3f6")
    label(92, 498, "Chân điều khiển driver", 25, bold=True)
    list_text(92, 536, [
        "Nano D5 → EN/IN1 PWM   ·   D6 → PH/IN2   ·   D9 → SLEEP",
        "Nano D8 ← FAULT, kéo lên 5 V qua 10 kΩ   ·   A0 ← CS",
        "VREF → 5,1 kΩ → GND_G   ·   Giới hạn dòng danh nghĩa ≈ 1,49 A",
    ], step=31)
    label(1167, 500, "Dây cấp encoder", 25, bold=True)
    list_text(1167, 536, ["Xanh dương → 5 V", "Xanh lá → GND_G"], step=31)

    rectangle(48, 700, 1784, 449)
    label(74, 713, "Lệnh đóng/mở và báo kẹp đủ", 32, bold=True)
    label(76, 768, "UR3e · standard I/O trong tủ", 24, UR, True)
    label(748, 768, "Cách ly quang", 24, bold=True)
    label(1150, 768, "Arduino · tín hiệu 5 V", 24, SIGNAL, True)
    for y, ur_text, middle, arduino in [
        (814, ("DO0 OPEN → 4,3 kΩ / 0,5 W → chân 1", "Chân 2 → 0V_UR"), "U1  VO617A-3",
         ("Chân 4 → D4, kéo lên 5 V qua 10 kΩ", "Chân 3 → GND_G")),
        (904, ("DO1 CLOSE → 4,3 kΩ / 0,5 W → chân 1", "Chân 2 → 0V_UR"), "U2  VO617A-3",
         ("Chân 4 → D7, kéo lên 5 V qua 10 kΩ", "Chân 3 → GND_G")),
        (994, ("24V_UR → chân 3", "Chân 4 → DI0 GRIP_OK"), "U3  AQY212EH",
         ("D12 → 560 Ω → chân 1", "Chân 2 → GND_G, D12 kéo xuống qua 100 kΩ")),
    ]:
        rectangle(74, y, 575, 72, "#f4effa")
        rectangle(737, y, 309, 72, "#eef3f7")
        rectangle(1136, y, 666, 72, "#e9f6f2")
        list_text(88, y + 6, ur_text, step=28, size=21)
        label(760, y + 21, middle, 24, bold=True)
        list_text(1150, y + 6, arduino, step=28, size=21)
        if middle.startswith("U3"):
            arrow(1136, y + 36, 1046, SIGNAL)
            arrow(737, y + 36, 649, UR)
        else:
            arrow(649, y + 36, 737, UR)
            arrow(1046, y + 36, 1136, SIGNAL)
    label(76, 1090, "U1/U2 có diode 1N4148 song song ngược chân 1–2. 0V_UR và GND_G ở hai miền cách ly.", 23, MUTED)

    rectangle(48, 1175, 1784, 265)
    label(74, 1189, "Cảm biến trên gripper", 32, bold=True)
    label(74, 1240, "2 × FUTEK FSH04856 · 111 N", 24, SIGNAL, True)
    list_text(74, 1277, ["Đỏ E+ → RED, đen E− → BLK", "Xanh S+ → GRN, trắng S− → WHT", "Một cầu đo cho mỗi HX711"])
    label(627, 1240, "2 × SparkFun HX711", 24, SIGNAL, True)
    list_text(627, 1277, ["VCC + VDD → 5 V, GND → GND_G", "Trái DAT → D10, CLK ← D11", "Phải DAT → A1, CLK ← A2"])
    label(1200, 1240, "2 × công tắc hành trình NC", 24, SIGNAL, True)
    list_text(1200, 1277, ["A3 mốc mở  ·  A4 giới hạn đóng", "COM → GND_G, NC → chân đọc", "Kéo lên 5 V qua 3,3 kΩ mỗi chân"])
    label(52, 1460, "Sơ đồ nguyên mẫu   ·   Bảng chân và trình tự kiểm tra trong DIEN-GRIPPER.md", 23, MUTED)

    image.save(Path(__file__).with_name("So-do-dau-noi-UR3e-Gripper.png"))


if __name__ == "__main__":
    make_diagram()
