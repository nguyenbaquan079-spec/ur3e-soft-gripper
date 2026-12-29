"""Plot the paired comparison and a fine-mesh finger instability example."""

import argparse
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib import font_manager
from matplotlib.patches import Ellipse, Rectangle

from mo_phong_fin_ray import DESIGN_LOAD
from tong_hop import read_csv


def sample(rows, name, width, offset, cg):
    matches = [float(r["minimum_support_N"]) for r in rows
               if r["configuration"] == name and float(r["front_width_mm"]) == width
               and float(r["rear_width_mm"]) == 150 and float(r["offset_front_mm"]) == offset
               and float(r["CG_toward_front_mm"]) == cg and float(r["mu"]) == 0
               and float(r["pivot_height_mm"]) == 132 and float(r["modulus_MPa"]) == 12
               and float(r["penalty_Nmm2"]) == .5]
    return min(matches) if matches else np.nan


def instability(rows, axis):
    for angle, color, name in ((24, "#17817c", "Đóng 24°"), (27, "#b84e3e", "Đóng 27°")):
        series = sorted((float(r["pull_mm"]), float(r["Fup_mu0_N"])) for r in rows
                        if float(r["angle_deg"]) == angle)
        if series:
            axis.plot(*np.array(series).T, "o-", color=color, label=name, lw=2.2, ms=4)
    axis.axhline(0, color="#697d86", lw=.8, ls="--")
    axis.set(title="Một ngón mất lực đỡ khi mẫu trượt", xlabel="Mẫu dịch xuống (mm)",
             ylabel="Lực đứng tại một ngón (N)")
    axis.legend(frameon=False)


def schematic(axis):
    axis.add_patch(Ellipse((8, 8), 136, 175, angle=8, color="#e9d9bf", alpha=.76))
    axis.axvline(0, color="#70848b", lw=.8, ls="--")
    for y, offset, color in ((40, 4, "#17817c"), (-40, 0, "#395674")):
        axis.axhline(y, color=color, lw=.8, ls="--")
        for side in (-1, 1):
            axis.add_patch(Rectangle((side*(80 - offset) - 9, y - 16), 18, 32,
                                     facecolor=color, edgecolor="none"))
    axis.scatter(8, 20, marker="x", color="#ad463a", s=62, zorder=5)
    axis.text(14, 23, "Trọng tâm lệch\nvề hàng hẹp", color="#ad463a", fontsize=9)
    axis.text(-103, 58, "Hàng hẹp", color="#17817c", weight="bold")
    axis.text(-103, -69, "Hàng rộng", color="#395674", weight="bold")
    axis.set(xlim=(-108, 108), ylim=(-96, 99), aspect="equal", title="Vị trí bốn ngón nhìn từ trên",
             xlabel="Ngang thân (mm)", ylabel="Dọc thân (mm)")


def plot(args):
    rows, snap = read_csv(args.summary), read_csv(args.snap)
    ttf = Path("C:/Windows/Fonts/segoeui.ttf")
    if ttf.exists():
        font_manager.fontManager.addfont(ttf)
        plt.rcParams["font.family"] = font_manager.FontProperties(fname=ttf).get_name()
    plt.rcParams.update({"font.size": 10, "axes.titleweight": "bold", "axes.labelcolor": "#1c3946",
                         "text.color": "#1c3946", "axes.spines.right": False, "axes.spines.top": False})
    fig, axes = plt.subplots(2, 2, figsize=(12.2, 8.5), dpi=170)
    fig.subplots_adjust(left=.083, right=.965, top=.85, bottom=.105, wspace=.29, hspace=.47)
    fig.suptitle("Fin Ray · Gắp mẫu 1,5 kg hẹp và lệch", x=.083, y=.966, ha="left", fontsize=24, weight="bold")
    fig.text(.083, .9, "Lực giữ nhỏ nhất khi mẫu dịch 0–3 mm · Không tính ma sát ở hai biểu đồ trên.",
             color="#49616d", size=11)
    left, right = axes[0]
    for name, label, color in (("Gốc 24°", "Gá gốc 24°", "#71879a"), (args.candidate, args.label, "#17817c")):
        widths = (90, 100, 110, 120)
        left.plot(widths, [sample(rows, name, w, 8, 20) for w in widths], "o-", color=color, label=label, lw=2.2)
        right.plot((0, 10, 20), [sample(rows, name, 120, 8, y) for y in (0, 10, 20)],
                   "o-", color=color, label=label, lw=2.2)
    left.set(xlabel="Bề ngang hàng hẹp (mm)", ylabel="Lực giữ quy đổi (N)", xticks=(90, 100, 110, 120),
             title="Lệch ngang 8 mm và dọc thân 20 mm")
    right.set(xlabel="Trọng tâm lệch về hàng hẹp (mm)", ylabel="Lực giữ quy đổi (N)", xticks=(0, 10, 20),
              title="Mẫu 120/150 mm, lệch ngang 8 mm")
    for axis in (left, right):
        axis.set_ylim(bottom=0)
        axis.axhline(DESIGN_LOAD, color="#a35936", ls="--", lw=1, label="Mốc thiết kế 24,3 N")
        axis.grid(axis="y", alpha=.2)
        axis.legend(loc="lower right", frameon=False, fontsize=9)
    instability(snap, axes[1, 0])
    schematic(axes[1, 1])
    fig.text(.083, .032, "Hình dưới bên trái · Mẫu 110 mm, ngón phía xa, gá +4 mm, mũi cong thêm 12 mm, lưới 0,9 mm.",
             color="#49616d", size=9)
    fig.savefig(args.output)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("summary", type=Path)
    parser.add_argument("snap", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--candidate", required=True)
    parser.add_argument("--label", required=True)
    plot(parser.parse_args())
