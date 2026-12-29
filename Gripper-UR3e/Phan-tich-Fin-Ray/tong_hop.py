"""Aggregate model runs and make the review plot for the four-finger gripper."""
import argparse
import csv
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
from matplotlib.patches import Ellipse
import numpy as np

from mo_phong_fin_ray import DESIGN_LOAD, Case, crosshead


def read_csv(file):
    with file.open(encoding="utf-8-sig") as stream:
        return list(csv.DictReader(stream))


def group(batch, case):
    return [r for r in batch if r["case"] == case]


def at(batch, case, displacement=0.0):
    return next(r for r in batch if r["case"] == case and float(r["pull_mm"]) == displacement)


def components(row, friction):
    n_h = float(row["Fx_N"])
    n_v = float(row["Fup_mu0_N"])
    return (n_h - friction*n_v, n_v + friction*n_h)


def row_capacity(left, right, friction):
    l_h, l_v = components(left, friction)
    r_h, r_v = components(right, friction)
    if min(l_h,r_h) < 1e-6:
        return 0
    horizontal = min(l_h, r_h)
    # The two sides may relax to balance their horizontal forces. This is an
    # optimistic force envelope, not the solution of a freely moving carcass.
    return max(0, horizontal * (l_v/l_h + r_v/r_h))


def gain(angle, linkage=()):
    return abs((crosshead(angle+0.01,*linkage)-crosshead(angle-0.01,*linkage))/np.deg2rad(.02))


def combined_case(batch, names, mu, cg_offset, pull, linkage=()):
    points = [at(batch, name, pull) for name in names]
    front_share = 0.5+cg_offset/80
    cap = min(row_capacity(*points[:2], mu)/front_share,
              row_capacity(*points[2:], mu)/(1-front_share))
    angle = float(points[0]["angle_deg"])
    assert all(float(p["angle_deg"]) == angle for p in points)
    screw = sum(float(r["moment_Nmm"]) for r in points) / gain(angle, linkage)
    return cap, screw


def combine(base, extension, imbalance):
    table = base + extension + imbalance
    aliases = [
        ("Hai hàng 150/150", ("nominal",)*4, 0.0),
        ("Hai hàng 135/160, trọng tâm lệch 20 mm về hàng hẹp",
         ("front_135",)*2+("rear_160",)*2, 20.0),
        ("Mẫu mềm hai hàng 120/150, lệch ngang 5 mm, đóng 16°",
         ("narrow_soft_proxy","narrow_soft_proxy_toward_16","rear_soft_away_16","rear_soft_toward_16"), 20.0),
        ("Mẫu mềm hai hàng 120/150, lệch ngang 5 mm, đóng 21°",
         ("narrow_soft_proxy_21","narrow_soft_proxy_toward_21","rear_soft_away_21","rear_soft_toward_21"), 20.0),
        ("Mẫu mềm hai hàng 120/150, lệch ngang 5 mm, đóng 24°",
         ("narrow_soft_proxy_24","narrow_soft_proxy_toward_24","rear_soft_away_24","rear_soft_toward_24"), 20.0),
        ("Mẫu mềm hai hàng 120/150, lệch ngang 5 mm, đóng 24°, căn lại dọc thân",
         ("narrow_soft_proxy_24","narrow_soft_proxy_toward_24","rear_soft_away_24","rear_soft_toward_24"), 10.0),
    ]
    rows = []
    for name, fingers, y in aliases:
        for mu in (0, .1, .2, .3):
            load_cases = [combined_case(table, fingers, mu, y, d) for d in (0, 1.5, 3)]
            alternative = [combined_case(table, fingers, mu, y, d, (22,12,65)) for d in (0, 1.5, 3)]
            rows.append({
                "case": name, "mu_assumed": mu, "cg_fore_aft_mm": y,
                "Fup_at_0mm_N": load_cases[0][0], "Fup_min_0_to_3mm_N": min(v[0] for v in load_cases),
                 "axial_at_0mm_N": load_cases[0][1], "axial_max_0_to_3mm_N": max(v[1] for v in load_cases),
                "axial_crank22x12_link65_max_N": max(v[1] for v in alternative),
            })
    return rows


def curves(batch, handle, names, mu):
    for case, label, color in names:
        points = group(batch, case)
        x = [float(row["pull_mm"]) for row in points]
        y = [4*components(row, mu)[1] for row in points]
        handle.plot(x, y, lw=2.25, label=label, color=color)


def plot(fine, fine_poses, baseline, extension, imbalance, toe, approach, out):
    ink, muted, teal, orange, red = "#12303f", "#49616d", "#197c79", "#ac6523", "#ad403c"
    ttf = Path("C:/Windows/Fonts/segoeui.ttf")
    if ttf.exists():
        font_manager.fontManager.addfont(ttf)
        plt.rcParams["font.family"] = font_manager.FontProperties(fname=ttf).get_name()
    plt.rcParams.update({"text.color": ink, "axes.labelcolor": ink, "xtick.color": muted,
                         "ytick.color": muted, "axes.edgecolor": "#a5b8bf", "font.size": 11})
    fig, axs = plt.subplots(2, 2, figsize=(14, 9.2), dpi=160)
    fig.set_facecolor("#ffffff")
    fig.subplots_adjust(left=.075, right=.972, bottom=.106, top=.86, wspace=.27, hspace=.45)
    fig.suptitle("Kiểm tra gripper Fin Ray cho mẫu gà 1,5 kg", x=.075, y=.972, ha="left",
                 weight="bold", fontsize=24)
    fig.text(.075,.908,"Mô hình tiếp xúc 2D · Kết quả theo giả định vật liệu, tiết diện và tư thế gắp",
             color=muted, size=12)

    mesh_ax = axs[0, 0]
    tri = fine_poses["triangles"]
    for sign, case, color in [(1,"nominal",teal),(-1,"nominal_stop",red)]:
        pregrip = fine_poses[case][0]
        mesh_ax.tripcolor(pregrip[:, 0]*sign, -pregrip[:, 1], tri,
                          facecolors=np.ones(len(tri)), cmap=matplotlib.colors.ListedColormap([color]),
                          vmin=0, vmax=1, linewidth=.15, edgecolors=color, alpha=.88, zorder=4)
    body = Case("nominal").center()
    mesh_ax.add_patch(Ellipse((body[0], -body[1]),150,100, facecolor="#efddc9", edgecolor="#9f7e5f"))
    mesh_ax.set(xlim=(-146, 146), ylim=(-137, 13), aspect="equal")
    mesh_ax.set_yticks((-125, -100, -75, -50, -25, 0))
    mesh_ax.set_title("Hai nghiệm tiếp xúc ở góc đóng 16°", loc="left", weight="bold")
    mesh_ax.text(-137, 5, "Cữ khe 5 mm", color=red, va="bottom", fontsize=10)
    mesh_ax.text(78, 5, "Ngón tự do", color=teal, va="bottom", fontsize=10)
    mesh_ax.axhline(-132, lw=.8, color="#a9b7bc", ls="--")
    mesh_ax.set_xlabel("Ngang tiết diện (mm)")
    mesh_ax.set_ylabel("Cao độ từ trục hàm (mm)")

    ax = axs[0, 1]
    names = [("nominal","150 × 100 mm, TPU 18 MPa",teal),
             ("nominal_stop","Cữ ngoài khe 5 mm",red)]
    curves(fine, ax, names, .1)
    batch = baseline + extension + imbalance
    for angle, front, color in ((16,"narrow_soft_proxy",orange),(24,"narrow_soft_proxy_24","#3b5796")):
        cases = (front, f"narrow_soft_proxy_toward_{angle}", f"rear_soft_away_{angle}", f"rear_soft_toward_{angle}")
        x = np.arange(0,6.01,1.5)
        y = [combined_case(batch, cases, .1, 20, pull)[0] for pull in x]
        ax.plot(x, y, color=color, lw=2.25, label=f"Hai hàng 120/150, bất lợi, {angle}°")
    ax.axhline(DESIGN_LOAD, ls="--", color=ink, lw=1.1, label="Mốc 24,3 N")
    ax.set(xlim=(0, 6), ylim=(-11,95), xlabel="Mẫu dịch xuống tương đối (mm)", ylabel="Lực đứng quy đổi cho 4 ngón (N)")
    ax.set_title("Giữ mẫu theo phương đứng", loc="left", weight="bold")
    ax.legend(loc="upper right", fontsize=9, frameon=False)
    ax.grid(alpha=.18)

    ax = axs[1, 0]
    for name, color in [(12,orange),(18,teal),(26,"#3b5796")]:
        rows = group(toe, f"tip_{name}_0")
        ax.plot([float(r["force_N"]) for r in rows], [float(r["toe_out_mm"]) for r in rows],
                label=f"TPU {name} MPa", lw=2.25, color=color)
    ax.axhline(6, ls="--", lw=1.1, color=ink, label="Mục tiêu xoè ≤ 6 mm")
    ax.set(xlim=(0,15.2), ylim=(0,36), xlabel="Lực ngang đặt ở đầu ngón (N)", ylabel="Độ xoè đầu ngón (mm)")
    ax.set_title("Thử uốn ngược khi không có mẫu", loc="left", weight="bold")
    ax.grid(alpha=.18)
    ax.legend(loc="upper left", fontsize=9, frameon=False)

    ax = axs[1, 1]
    angles = (-11,-15,-17,-19)
    bar_x = np.arange(4)
    for index, (offset,color) in enumerate(((0,teal),(5,"#627bab"),(8,orange))):
        clear = [min(float(r["min_lateral_gap_mm"]) for r in approach
                     if float(r["open_angle_deg"]) == angle and float(r["width_mm"]) == 170
                     and float(r["offset_mm"]) == offset) for angle in angles]
        ax.bar(bar_x+(index-1)*.22, clear, width=.21, label=f"Lệch ngang {offset} mm", color=color)
    ax.set_xticks(bar_x, [f"{a}°" for a in angles])
    ax.axhline(0,color=ink,lw=.9)
    ax.set_ylabel("Khe hở ngang nhỏ nhất (mm)")
    ax.set_xlabel("Góc mở mỗi hàm so với phương đứng")
    ax.set_title("Đường hạ xuống mẫu rộng 170 mm", loc="left", weight="bold")
    ax.grid(axis="y", alpha=.16)
    ax.legend(loc="upper left",fontsize=9,frameon=False)
    fig.text(.075,.035,"Lực giữ dùng hệ số ma sát giả định 0,10 trên phản lực pháp tuyến. "
             "Góc và khe cữ là thông số khảo sát.", fontsize=10,color=muted)
    fig.savefig(out)
    plt.close(fig)


def main(root, out):
    out.mkdir(parents=True, exist_ok=True)
    baseline = read_csv(root/"results/contact-1.3.csv")
    fine = read_csv(root/"results/contact-0.9.csv")
    coarse = read_csv(root/"check/contact-1.85.csv")
    extension = read_csv(root/"extended/contact-1.3.csv")
    imbalance = read_csv(root/"imbalanced/contact-1.3.csv")
    settle = read_csv(root/"settle/contact-0.9.csv")
    toe = read_csv(root/"results/tip-0.9.csv")
    approach = read_csv(root/"imbalanced/approach-1.3.csv")
    aggregate = combine(baseline, extension, imbalance)
    with (out/"ket_qua_toan_bo.csv").open("w", encoding="utf-8-sig", newline="") as file:
        rows = []
        for name, size, batch in [("nominal_and_sweep", 1.3, baseline), ("fine_mesh", .9, fine),
                                  ("coarse_mesh", 1.85, coarse), ("combined_loading", 1.3, extension),
                                  ("imbalanced_sides", 1.3, imbalance), ("settle", .9, settle)]:
            rows.extend({"run": name, "mesh_mm": size, **r} for r in batch)
        fields = list(dict.fromkeys(key for row in rows for key in row))
        writer = csv.DictWriter(file, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)
    data = [
        ("ket_qua_bon_ngon.csv",aggregate),
        ("do_xoe_ngon.csv",toe),
        ("khe_ho_khi_ha.csv",approach),
    ]
    for filename, batch in data:
        with (out/filename).open("w", encoding="utf-8-sig", newline="") as file:
            header = csv.DictWriter(file, fieldnames=list(batch[0]))
            header.writeheader()
            header.writerows(batch)
    with np.load(root/"results/poses-0.9.npz") as geometry:
        plot(fine, geometry, baseline, extension, imbalance, toe, approach, out/"Mo-phong-kiem-tra-Fin-Ray.png")
    for row in aggregate:
        if row["mu_assumed"] in (0,.1):
            print(f"{row['mu_assumed']:.1f} {row['case']}: {row['Fup_at_0mm_N']:.1f} N at start, "
                  f"min {row['Fup_min_0_to_3mm_N']:.1f} N, axial max {row['axial_max_0_to_3mm_N']:.0f}/{row['axial_crank22x12_link65_max_N']:.0f} N (old/new)")
    print("settle nominal, 4 finger values")
    for p in (-21,-15,-9,-6,-3,0,3):
        row = at(settle,"nominal",p)
        print(p, [round(4*components(row,mu)[1],1) for mu in (0,.1)])
    print("worst access case W=170 mm over H=85–115 mm")
    for angle in (-11,-15,-17,-19):
        vals = [min(float(r["min_lateral_gap_mm"]) for r in approach
                    if float(r["open_angle_deg"]) == angle and float(r["width_mm"]) == 170
                    and float(r["offset_mm"]) == offset) for offset in (0,5,8)]
        print(angle, [round(x,2) for x in vals],
              [round(crosshead(angle)-crosshead(a),1) for a in (16,21,24)])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("output",type=Path)
    args = parser.parse_args()
    main(args.root, args.output)
