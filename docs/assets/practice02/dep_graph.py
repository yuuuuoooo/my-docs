"""生成 Pi Agent 模块层级与直接依赖关系图。

数据来源：
- packages/*/package.json 的 dependencies / devDependencies
- packages/*/src 中对 @earendil-works/* 的实际 import 扫描
箭头方向统一为「使用方 -> 被依赖方」。
运行：python dep_graph.py，输出 dependency-graph.png / .svg
"""

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch
from matplotlib.font_manager import FontProperties
import os

matplotlib.rcParams["svg.fonttype"] = "none"
FONT = FontProperties(family="Microsoft YaHei", size=9)
FONT_SMALL = FontProperties(family="Microsoft YaHei", size=7)
FONT_TITLE = FontProperties(family="Microsoft YaHei", size=13, weight="bold")

NODE_W, NODE_H = 14.0, 5.6

LAYERS = {
    "L3": dict(x=22, color="#fce7f3", edge="#db2777", label="L3 集成与执行层"),
    "L2": dict(x=44, color="#fef3c7", edge="#d97706", label="L2 核心运行时层"),
    "L1": dict(x=66, color="#dcfce7", edge="#16a34a", label="L1 模型与框架层"),
    "L0": dict(x=88, color="#dbeafe", edge="#2563eb", label="L0 基础层"),
}

NODES = {
    # name: (column layer, y, package)
    "coding-agent": ("L3", 60, "pi-coding-agent"),
    "env": ("L3", 26, "pi-env"),
    "agent": ("L2", 72, "pi-agent-core"),
    "durable": ("L2", 42, "pi-durable"),
    "ai": ("L1", 78, "pi-ai"),
    "chord": ("L1", 44, "chord"),
    "telemetry": ("L0", 88, "pi-telemetry"),
    "schema": ("L0", 72, "pi-schema"),
    "codemode": ("L0", 56, "pi-codemode"),
    "mcp": ("L0", 40, "pi-mcp"),
    "tui": ("L0", 24, "pi-tui"),
}

EDGES = [
    ("coding-agent", "agent", 0.0),
    ("coding-agent", "ai", 0.18),
    ("coding-agent", "codemode", 0.0),
    ("coding-agent", "mcp", 0.18),
    ("coding-agent", "tui", -0.2),
    ("env", "durable", 0.0),
    ("env", "chord", 0.1),
    ("agent", "ai", 0.0),
    ("agent", "schema", 0.0),
    ("durable", "chord", 0.0),
    ("durable", "ai", -0.12),
    ("durable", "codemode", 0.0),
    ("durable", "schema", -0.1),
    ("durable", "telemetry", -0.2),
    ("chord", "schema", 0.0),
    ("chord", "telemetry", 0.1),
    ("ai", "schema", 0.0),
    ("ai", "telemetry", 0.0),
]

DEV_NODE = ("evals", 50, 86, "pi-evals（dev）")
DEV_EDGES = [("evals", "coding-agent", -0.3), ("evals", "ai", 0.0)]

fig, ax = plt.subplots(figsize=(13.5, 8.6), dpi=170)
ax.set_xlim(0, 100)
ax.set_ylim(4, 100)
ax.axis("off")

# 层带与层标签
for key, info in LAYERS.items():
    x = info["x"]
    ax.axvspan(x - 8.5, x + 8.5, ymin=6, ymax=92, color=info["color"], alpha=0.30, zorder=0)
    ax.text(x, 95.5, info["label"], fontproperties=FontProperties(family="Microsoft YaHei", size=9, weight="bold"),
            color=info["edge"], ha="center", va="center", zorder=1)
    ax.plot([x - 8.5, x + 8.5], [93, 93], color=info["edge"], lw=0.9, alpha=0.6, zorder=0)


def draw_node(name, x, y, color, edge, package, dashed=False):
    box = FancyBboxPatch(
        (x - NODE_W / 2, y - NODE_H / 2), NODE_W, NODE_H,
        boxstyle="round,pad=0.02,rounding_size=0.8",
        facecolor=color, edgecolor=edge, linewidth=1.8 if not dashed else 1.1,
        linestyle="dashed" if dashed else "solid", zorder=3,
    )
    ax.add_patch(box)
    ax.text(x, y + 0.75, name, fontproperties=FontProperties(family="Microsoft YaHei", size=9.5, weight="bold"),
            ha="center", va="center", zorder=4)
    ax.text(x, y - 1.5, package, fontproperties=FONT_SMALL, color="#4b5563",
            ha="center", va="center", zorder=4)


for name, (layer, y, package) in NODES.items():
    info = LAYERS[layer]
    draw_node(name, info["x"], y, info["color"], info["edge"], package)

dev_name, dev_x, dev_y, dev_pkg = DEV_NODE
draw_node(dev_name, dev_x, dev_y, "#f3f4f6", "#9ca3af", dev_pkg, dashed=True)


def connect(src, dst, rad=0.0, color="#4b5563", lw=1.5, dashed=False):
    if src in NODES:
        layer, sy, _ = NODES[src]
        sx, ex = LAYERS[layer]["x"], LAYERS[NODES[dst][0]]["x"]
        dy = NODES[dst][1]
        x1, y1 = sx + NODE_W / 2, sy
        x2, y2 = ex - NODE_W / 2, dy
    else:
        sx, sy, _ = None, None, None
        x1, y1 = dev_x, dev_y
        ex = LAYERS[NODES[dst][0]]["x"]
        x2, y2 = ex - NODE_W / 2, NODES[dst][1]
    arrow = FancyArrowPatch(
        (x1, y1), (x2, y2),
        connectionstyle=f"arc3,rad={rad}",
        arrowstyle="-|>", mutation_scale=11,
        color=color, linewidth=lw, linestyle="dashed" if dashed else "solid",
        shrinkA=0, shrinkB=0, zorder=2, alpha=0.9,
    )
    ax.add_patch(arrow)


for src, dst, rad in EDGES:
    connect(src, dst, rad, color=LAYERS[NODES[src][0]]["edge"], lw=1.4)
for src, dst, rad in DEV_EDGES:
    connect(src, dst, rad, color="#9ca3af", lw=1.1, dashed=True)

ax.text(50, 99, "Pi Agent 模块层级与直接依赖（箭头：使用方 → 被依赖方）",
        fontproperties=FONT_TITLE, ha="center", va="center")

ax.plot([2, 8], [9, 9], color="#4b5563", lw=1.4)
ax.text(9, 9, "运行时依赖 dependencies，源码存在 import", fontproperties=FONT_SMALL, va="center")
ax.plot([46, 52], [9, 9], color="#9ca3af", lw=1.1, linestyle="dashed")
ax.text(53, 9, "开发依赖 devDependencies，不参与 npm run build", fontproperties=FONT_SMALL, va="center")
ax.text(50, 5.6, "层级依据：按被依赖深度划分，L0 不依赖任何内部包，逐层加 1；env 与 coding-agent 深度同为 3",
        fontproperties=FONT_SMALL, color="#6b7280", ha="center", va="center")

plt.tight_layout()
out_dir = os.path.dirname(os.path.abspath(__file__))
fig.savefig(os.path.join(out_dir, "dependency-graph.png"), bbox_inches="tight", facecolor="white")
fig.savefig(os.path.join(out_dir, "dependency-graph.svg"), bbox_inches="tight", facecolor="white")
print("saved:", out_dir)
