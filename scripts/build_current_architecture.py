"""Draw the implemented decision pipeline and the paired experiment workflow."""

# ruff: noqa: E501, RUF001 -- Long Turkish figure labels are kept together.

from __future__ import annotations

import os
from itertools import pairwise
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "docs/advisor_assets"
MPL_CONFIG = ROOT / "artifacts/matplotlib_cache"
MPL_CONFIG.mkdir(parents=True, exist_ok=True)
os.environ.setdefault("MPLCONFIGDIR", str(MPL_CONFIG))

import matplotlib  # noqa: E402

matplotlib.use("Agg")

import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.axes import Axes  # noqa: E402
from matplotlib.figure import Figure  # noqa: E402
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch  # noqa: E402
from matplotlib.path import Path as PlotPath  # noqa: E402

INK = "#243749"
BLUE = "#e6eff9"
GREEN = "#e7f2ec"
AMBER = "#fff0d9"
PURPLE = "#f0eafa"
GREY = "#f1f4f7"
RED = "#a13c46"


def box(
    ax: Axes,
    x: float,
    y: float,
    width: float,
    height: float,
    title: str,
    body: str,
    color: str,
    *,
    edge: str = INK,
) -> None:
    ax.add_patch(
        FancyBboxPatch(
            (x, y),
            width,
            height,
            boxstyle="round,pad=0.035,rounding_size=0.09",
            facecolor=color,
            edgecolor=edge,
            linewidth=1.05,
        )
    )
    center = x + width / 2
    ax.text(
        center,
        y + height - 0.23,
        title,
        ha="center",
        va="top",
        fontsize=9.2,
        fontweight="bold",
        color=edge,
    )
    ax.text(
        center,
        y + (height - 0.55) / 2,
        body,
        ha="center",
        va="center",
        fontsize=8.6,
        linespacing=1.35,
        color=INK,
    )


def arrow(
    ax: Axes,
    points: list[tuple[float, float]],
    *,
    dashed: bool = False,
    color: str = INK,
) -> None:
    ax.add_patch(
        FancyArrowPatch(
            path=PlotPath(points),
            arrowstyle="-|>",
            mutation_scale=12,
            linewidth=1.25,
            color=color,
            linestyle="--" if dashed else "-",
        )
    )


def canvas(title: str, subtitle: str, height: float) -> tuple[Figure, Axes]:
    fig, ax = plt.subplots(figsize=(7.2, height))
    fig.subplots_adjust(left=0.025, right=0.98, top=0.975, bottom=0.025)
    ax.set_xlim(-0.2, 10.8)
    ax.set_ylim(0, 15)
    ax.axis("off")
    ax.text(0.2, 14.75, title, fontsize=14, fontweight="bold", color=INK)
    ax.text(0.2, 14.28, subtitle, fontsize=8.6, color="#52677a")
    return fig, ax


def save(fig: Figure, name: str) -> None:
    OUTPUT.mkdir(parents=True, exist_ok=True)
    fig.savefig(OUTPUT / f"{name}.png", dpi=240, bbox_inches="tight")
    fig.savefig(OUTPUT / f"{name}.svg", bbox_inches="tight", metadata={"Date": None})
    svg = OUTPUT / f"{name}.svg"
    lines = svg.read_text(encoding="utf-8").splitlines()
    svg.write_bytes(("\n".join(line.rstrip() for line in lines) + "\n").encode("utf-8"))
    plt.close(fig)


def decision_pipeline() -> None:
    fig, ax = canvas(
        "Uçtan uca karar mimarisi",
        "Uygulanan geliştirme deneyi · ölçümler: 02.12.2026 · şema: 04.12.2026",
        9.8,
    )
    nodes = [
        (
            12.5,
            1.05,
            "1  Görev metni",
            "Örnek: ‘Buluta gönderme; 50 ms içinde bitir.’",
            BLUE,
        ),
        (
            10.5,
            1.5,
            "2  Gereksinim çıkarımı → kayıtlı tahmin",
            "Qwen3-8B QLoRA / TF-IDF / E5 / kural / sabit profil\n"
            "Her yöntem ayrı denenir; aynı anda birleştirilmez.",
            BLUE,
        ),
        (
            8.2,
            1.8,
            "3  Ortak sayısal karar girdisi",
            "8 alanlı JSON → izinler, son tarih, güvenilirlik, doğruluk\n"
            "Güncel ana karşılaştırma: confidence = 1,0; fallback kapalı.\n"
            "Ham etiketler değiştirilmez.",
            AMBER,
        ),
        (
            5.9,
            1.7,
            "4  Offloading karar vericisi: MaskablePPO",
            "MultiInputPolicy: ileri beslemeli MLP\n"
            "Girdi: gereksinimler + fiziksel özellikler + maske\n"
            "Greedy, fixed ve random ayrı karşılaştırılır.",
            GREEN,
        ),
        (
            3.85,
            1.3,
            "5  Bir yürütme hedefi seçilir",
            "Cihaz  /  edge 0  /  edge 1  /  edge 2  /  cloud\n"
            "Görev tek parçadır; kaynak tahsisi eylemi yoktur.",
            GREEN,
        ),
        (
            1.25,
            1.9,
            "6  Ortak fizik çekirdeği ve sonuç ölçümü",
            "Aktarım, işlem, kuyruk, arıza ve batarya hesabı\n"
            "Gecikme · enerji · başarı · gereksinim ihlalleri\n"
            "Sistem durumu bir sonraki görev için güncellenir.",
            PURPLE,
        ),
    ]
    for y, height, title, body, color in nodes:
        box(ax, 3.75, y, 6.0, height, title, body, color)
    for upper, lower in pairwise(nodes):
        arrow(ax, [(6.75, upper[0] - 0.05), (6.75, lower[0] + lower[1] + 0.05)])
    box(
        ax,
        0.2,
        12.5,
        3.0,
        1.05,
        "Mevcut kapsam",
        "Gerçek izlerden beslenen\nhibrit simülasyon.",
        GREY,
    )
    box(
        ax,
        0.2,
        10.5,
        3.0,
        1.5,
        "Çıkarıcının bilgi sınırı",
        "Yalnız görev metnini görür.\nAğ durumu ve doğru cevap\nçıkarıcı girdisine eklenmez.",
        GREY,
    )
    box(
        ax,
        0.2,
        8.2,
        3.0,
        1.8,
        "Karara bağlı olmayanlar",
        "Sektör, enerji önceliği,\nbölünebilirlik. Privacy sınıfı\ntek başına yasak üretmez.",
        GREY,
    )
    box(
        ax,
        0.2,
        5.9,
        3.0,
        1.7,
        "Güncel fiziksel gözlem",
        "Görev boyutu ve hesap yükü,\nbatarya, kuyruk, hedeflerin\ngecikme/enerji önizlemeleri.",
        PURPLE,
    )
    box(
        ax,
        0.2,
        3.85,
        3.0,
        1.3,
        "Fiziksel veri kaynakları",
        "UCI + BUPT + EUA\n+ NEP dağılım özetleri",
        PURPLE,
    )
    box(
        ax,
        0.2,
        1.25,
        3.0,
        1.9,
        "Doğru gereksinimler",
        "A/B + ayrı hakem referansı\nBaşarı ve ihlal için kullanılır.\nReferanslı kontrol de ayrıca\naynı arayüzle denenir.",
        "#faedef",
        edge=RED,
    )
    arrow(ax, [(3.23, 6.75), (3.69, 6.75)])
    arrow(ax, [(1.7, 5.2), (1.7, 5.84)])
    arrow(ax, [(3.23, 4.3), (3.48, 4.3), (3.48, 2.65), (3.69, 2.65)])
    arrow(ax, [(3.23, 1.9), (3.69, 1.9)], dashed=True, color=RED)
    ax.text(
        0.2,
        0.55,
        "Şema, model tahminleriyle çalışan koşulu gösterir. Referanslı ve semantiksiz kontroller ayrıdır.\n"
        "Karar kalitesi kayıtlı JSON ile ölçülür; canlı Qwen çıkarım süresi fiziksel gecikmeye eklenmedi.",
        fontsize=8.1,
        color="#52677a",
        va="center",
        linespacing=1.4,
    )
    save(fig, "offloading_architecture_current")


def training_and_evaluation() -> None:
    fig, ax = canvas(
        "Eğitim ve değerlendirme ayrı süreçlerdir",
        "59 insan referanslı metin eğitimde kullanılmaz · değerlendirmede ağırlıklar dondurulur",
        9.0,
    )
    box(
        ax,
        0.2,
        11.6,
        4.4,
        1.55,
        "Ortak eğitim havuzu: 4.311 metin",
        "İnşa/makine etiketleri\n32 örnek insan tarafından denetlendi.",
        BLUE,
    )
    box(
        ax,
        5.3,
        11.6,
        4.4,
        1.55,
        "Değerlendirme: 59 metin / 32 cihaz",
        "A/B + ayrı hakem; validation verisi\nİnsan etiketleri tahminlerden ayrı tutulur.",
        "#faedef",
        edge=RED,
    )
    box(
        ax,
        0.2,
        8.8,
        4.4,
        1.9,
        "Çıkarıcıların ayrı eğitimi",
        "TF-IDF ve frozen E5 sınıflandırıcıları,\nfine-tuned E5 ve Qwen3-8B QLoRA.\n"
        "Her çıkarıcı için bir eğitim tohumu.",
        BLUE,
    )
    box(
        ax,
        5.3,
        8.8,
        4.4,
        1.9,
        "59 metinde dondurulmuş tahmin",
        "Eğitilmiş çıkarıcı yalnız metni işler.\nJSON tahminleri kaynak özetleriyle saklanır.\n"
        "Sabit profil ve kural da aynı görevleri görür.",
        AMBER,
    )
    box(
        ax,
        0.2,
        5.9,
        4.4,
        1.95,
        "PPO ayrıca eğitilir",
        "400 fiziksel eğitim bölümü; inşa referansları\n5 tohum × 3 PPO koşulu × 2 bilgi koşulu\n"
        "30 politika; her biri 151.552 gerçek adım",
        GREEN,
    )
    box(
        ax,
        5.3,
        5.9,
        4.4,
        1.95,
        "Ortak fiziksel senaryo üretimi",
        "UCI + BUPT + EUA + NEP özetleri\nAyrı fiziksel eğitim/değerlendirme havuzları\n"
        "Temiz ve gürültülü önizleme",
        PURPLE,
    )
    box(
        ax,
        0.2,
        3.0,
        9.5,
        1.95,
        "Eşleştirilmiş offloading değerlendirmesi",
        "Her çıkarıcı için aynı tohum/koşul içinde aynı PPO ağırlıkları ve fiziksel olaylar.\n"
        "60 bölüm × 64 görev = 3.840 karar/koşul; PPO güncellenmez.\n"
        "Maskeli, ceza tabanlı ve semantiksiz PPO; greedy/fixed/random kontrolleri.",
        GREEN,
    )
    box(
        ax,
        0.2,
        0.35,
        9.5,
        1.85,
        "Sonuçların insan referansıyla ölçülmesi",
        "Başarı · kesin ihlal · gecikme · enerji; 2.000 eşleştirilmiş bölüm bootstrap'ı ve Holm.\n"
        "3.840 karar, 3.840 ayrı insan metni değildir: aynı 59 metin farklı fiziksel olaylarda kullanılır.\n"
        "Bu bir geliştirme ölçümüdür; bağımsız final test açık kalır.",
        PURPLE,
    )
    arrow(ax, [(2.4, 11.54), (2.4, 10.76)])
    arrow(ax, [(4.66, 9.8), (5.24, 9.8)])
    arrow(ax, [(7.5, 11.54), (7.5, 10.76)])
    arrow(ax, [(0.14, 12.25), (-0.05, 12.25), (-0.05, 6.8), (0.14, 6.8)])
    arrow(ax, [(5.24, 6.8), (4.66, 6.8)])
    arrow(ax, [(2.4, 5.84), (2.4, 5.01)])
    arrow(ax, [(7.5, 5.84), (7.5, 5.01)])
    arrow(ax, [(9.76, 9.6), (10.03, 9.6), (10.03, 4.15), (9.76, 4.15)])
    arrow(
        ax,
        [(9.76, 12.45), (10.45, 12.45), (10.45, 1.3), (9.76, 1.3)],
        dashed=True,
        color=RED,
    )
    ax.text(
        10.62,
        7.5,
        "İnsan referansı: yalnız sonuç ölçümüne",
        rotation=90,
        va="center",
        ha="center",
        fontsize=8.1,
        color=RED,
    )
    arrow(ax, [(4.95, 2.94), (4.95, 2.26)])
    save(fig, "offloading_training_evaluation")


def main() -> None:
    plt.rcParams.update(
        {
            "font.family": "DejaVu Sans",
            "svg.fonttype": "none",
            "svg.hashsalt": "offloading-architecture-20261204",
        }
    )
    decision_pipeline()
    training_and_evaluation()
    print("Built current architecture and training/evaluation figures (PNG + SVG).")


if __name__ == "__main__":
    main()
