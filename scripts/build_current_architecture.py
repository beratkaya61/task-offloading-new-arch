"""Draw a concise, accurate view of the implemented offloading pipeline."""

# ruff: noqa: RUF001 -- Turkish figure labels use dotless i.

from __future__ import annotations

import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "docs/advisor_assets"
MPL_CONFIG = ROOT / "artifacts/matplotlib_cache"
MPL_CONFIG.mkdir(parents=True, exist_ok=True)
os.environ.setdefault("MPLCONFIGDIR", str(MPL_CONFIG))

import matplotlib  # noqa: E402

matplotlib.use("Agg")

import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch  # noqa: E402
from matplotlib.path import Path as PlotPath  # noqa: E402


def main() -> None:
    plt.rcParams.update(
        {
            "font.family": "DejaVu Sans",
            "svg.fonttype": "none",
            "svg.hashsalt": "simple-current-offloading-20261204",
        }
    )
    fig, ax = plt.subplots(figsize=(7.2, 4.6))
    fig.subplots_adjust(left=0.025, right=0.985, top=0.98, bottom=0.03)
    ax.set(xlim=(0, 10), ylim=(0, 6))
    ax.axis("off")
    ink = "#263b50"
    ax.text(
        0.2,
        5.65,
        "Mevcut sistem: anlama → hedef seçme → ölçme",
        fontsize=12,
        weight="bold",
        color=ink,
    )
    ax.text(
        0.2,
        5.22,
        "Dinamik CPU / bant genişliği tahsisi henüz uygulanmadı.",
        fontsize=9.2,
        color="#a23d46",
    )

    def box(x: float, y: float, w: float, title: str, body: str, color: str) -> None:
        ax.add_patch(
            FancyBboxPatch(
                (x, y),
                w,
                1.05,
                boxstyle="round,pad=0.03,rounding_size=0.08",
                facecolor=color,
                edgecolor=ink,
                linewidth=1.1,
            )
        )
        ax.text(
            x + w / 2,
            y + 0.8,
            title,
            ha="center",
            va="center",
            fontsize=9.1,
            weight="bold",
            color=ink,
        )
        ax.text(
            x + w / 2,
            y + 0.32,
            body,
            ha="center",
            va="center",
            fontsize=8.6,
            linespacing=1.3,
            color=ink,
        )

    def arrow(points: list[tuple[float, float]], *, dashed: bool = False) -> None:
        ax.add_patch(
            FancyArrowPatch(
                path=PlotPath(points),
                arrowstyle="-|>",
                mutation_scale=12,
                linewidth=1.3,
                color="#a23d46" if dashed else ink,
                linestyle="--" if dashed else "-",
            )
        )

    box(
        0.2,
        3.65,
        2.45,
        "Görev metni",
        "Kullanıcının isteği\nve açık kısıtları",
        "#e6eff9",
    )
    box(
        3.15,
        3.65,
        3.05,
        "Gereksinim çıkarıcı",
        "Qwen3-8B / TF-IDF / E5\nYapılandırılmış gereksinimler",
        "#e6eff9",
    )
    box(
        6.9, 3.65, 2.9, "MaskablePPO", "Gereksinim + durum\n→ yürütme hedefi", "#e6f2eb"
    )
    box(
        6.9,
        1.95,
        2.9,
        "Fiziksel durum",
        "Ağ, sunucu kuyruğu,\ngörev boyutu ve batarya",
        "#eee9f7",
    )
    box(
        3.15,
        1.95,
        3.05,
        "Seçilen hedef",
        "Cihaz / üç edge / cloud\nGörev tek hedefte çalışır",
        "#e6f2eb",
    )
    box(
        0.2,
        0.35,
        2.45,
        "Doğru gereksinimler",
        "İnsan A/B ve\nayrı hakem referansı",
        "#faedef",
    )
    box(
        3.15,
        0.35,
        6.65,
        "Ortak simülasyon ve sonuç ölçümü",
        "Gecikme · enerji · görev başarısı · gereksinim ihlalleri",
        "#eee9f7",
    )
    arrow([(2.7, 4.18), (3.1, 4.18)])
    arrow([(6.25, 4.18), (6.85, 4.18)])
    arrow([(8.35, 3.05), (8.35, 3.6)])
    arrow([(6.85, 3.9), (6.55, 3.9), (6.55, 2.48), (6.25, 2.48)])
    arrow([(4.68, 1.9), (4.68, 1.45)])
    arrow([(2.7, 0.88), (3.1, 0.88)], dashed=True)
    ax.text(
        0.2,
        1.98,
        "Greedy aynı bilgiyle\nayrı karşılaştırılır.",
        fontsize=8.9,
        color=ink,
        linespacing=1.4,
    )
    OUTPUT.mkdir(parents=True, exist_ok=True)
    name = "offloading_architecture_simple"
    fig.savefig(OUTPUT / f"{name}.png", dpi=240, bbox_inches="tight")
    svg = OUTPUT / f"{name}.svg"
    fig.savefig(svg, bbox_inches="tight", metadata={"Date": None})
    lines = svg.read_text(encoding="utf-8").splitlines()
    svg.write_bytes(("\n".join(line.rstrip() for line in lines) + "\n").encode("utf-8"))
    plt.close(fig)
    print("Built simplified current architecture (PNG + SVG).")


if __name__ == "__main__":
    main()
