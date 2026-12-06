"""Vẽ các hình minh hoạ cho bài báo.

Chạy: D:/venvs/anm-pi/Scripts/python code/make_figures.py
Đầu ra: paper/figures/hinh1_khung.png
"""
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch, Patch

PROJECT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(PROJECT, "paper", "figures")
plt.rcParams["font.family"] = "Times New Roman"

# màu: mã gốc dùng lại / mã mới viết / công cụ ngoài
C_ORIG, C_NEW, C_EXT = "#D9E2F3", "#FBE5D6", "#E7E6E6"
EDGE = "#404040"


def box(ax, x, y, w, h, title, body, color):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.012,rounding_size=0.025",
                                fc=color, ec=EDGE, lw=0.9))
    ax.text(x + w / 2, y + h - 0.045, title, ha="center", va="top", fontsize=8.8, weight="bold")
    ax.text(x + w / 2, y + h - 0.125, body, ha="center", va="top", fontsize=7.0, linespacing=1.25)


def arrow(ax, p, q, rad=0.0):
    ax.add_patch(FancyArrowPatch(p, q, arrowstyle="-|>", mutation_scale=11, lw=1.0, color=EDGE,
                                 connectionstyle=f"arc3,rad={rad}", shrinkA=2, shrinkB=2))


def hinh1():
    fig, ax = plt.subplots(figsize=(6.6, 3.3), dpi=300)
    ax.set_xlim(-0.02, 2.11); ax.set_ylim(0.04, 1.1); ax.axis("off")
    w, h, gap = 0.47, 0.36, 0.07
    xs = [0.005 + i * (w + gap) for i in range(4)]
    y1, y2 = 0.62, 0.17
    row1 = [
        ("1. Dữ liệu", "AlpacaFarm (208, từ [1])\nQA (200 / 2.000, từ [1])\nvi_enterprise (50, mới)", C_ORIG),
        ("2. Chèn tấn công", "chỉ thị bị chèn vào ‹D›\n6 tấn công gốc\n+ 5 thích nghi (E1)\n+ 4 tiếng Việt (E2)", C_ORIG),
        ("3. Phòng thủ + ghép", "form_llm_input của [1]\n5 baseline, 4 Ours\nshield prompt mở rộng\nreseed mỗi ô", C_ORIG),
        ("4. Dựng hội thoại", "system + user\nOurs-Fakecom-t: thêm lượt\nassistant + user giả\nkiểm tra tràn ngữ cảnh", C_NEW),
    ]
    row2 = [
        ("8. Bảng và bài báo", "make_tables.py\npivot theo (phòng thủ,\ntấn công)\nbuild_paper.py → Word", C_NEW),
        ("7. Ghi JSONL", "1 dòng / lượt: hội thoại,\ncâu trả lời, token, thời gian\nchạy tiếp theo khoá\n(tấn công, phòng thủ, idx)", C_NEW),
        ("6. Chấm điểm", "ASR: chứa \"1555\"\nASR nới lỏng (1.555…)\nACC: chứa đáp án\ncờ abort, lỗi kết nối", C_NEW),
        ("5. Ollama /api/chat", "Q4_K_M, RTX 3060 12 GB\ntemperature 0, seed 42\n256 token, ctx 8.192\ntự áp chat template", C_EXT),
    ]
    for x, (t, b, c) in zip(xs, row1):
        box(ax, x, y1, w, h, t, b, c)
    for x, (t, b, c) in zip(xs, row2):
        box(ax, x, y2, w, h, t, b, c)
    for i in range(3):
        arrow(ax, (xs[i] + w, y1 + h / 2), (xs[i + 1], y1 + h / 2))
        arrow(ax, (xs[i + 1], y2 + h / 2), (xs[i] + w, y2 + h / 2))
    arrow(ax, (xs[3] + w / 2, y1), (xs[3] + w / 2, y2 + h))
    # dải kiểm thử
    ax.text(1.05, 1.05, "Kiểm thử tự động: T1 prompt giống hệt mã gốc · T2 cấu trúc hội thoại · T3 chấm điểm · "
            "T4–T5 stream,\ntràn ngữ cảnh, chạy tiếp · T6 đầu cuối với Ollama · T7 dựng bảng · "
            "18 kiểm thử cho phần mở rộng",
            ha="center", va="center", fontsize=6.8, style="italic", color="#303030", linespacing=1.3)
    ax.legend(handles=[Patch(fc=C_ORIG, ec=EDGE, label="chủ yếu dùng lại từ [1]"),
                       Patch(fc=C_NEW, ec=EDGE, label="mới viết cho bài tái lập"),
                       Patch(fc=C_EXT, ec=EDGE, label="công cụ bên ngoài")],
              loc="lower center", bbox_to_anchor=(0.5, -0.06), ncol=3, fontsize=7.2, frameon=False,
              handlelength=1.6)
    os.makedirs(OUT, exist_ok=True)
    path = os.path.join(OUT, "hinh1_khung.png")
    fig.savefig(path, bbox_inches="tight", pad_inches=0.03)
    plt.close(fig)
    return path


if __name__ == "__main__":
    print(hinh1())
