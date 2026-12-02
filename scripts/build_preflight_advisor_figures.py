# ruff: noqa: RUF001
"""Draw the current, explicitly development-only advisor figures."""

from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from task_offloading.semantic.experiment import load_json_object

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data/semantic_benchmark/expanded_v2/annotation/preflight"
OUT = ROOT / "docs/advisor_assets"
NAMES = ("tfidf", "e5_frozen", "e5_finetuned", "qwen3_8b_qlora")
LABELS = ("TF-IDF", "Frozen E5", "Fine-tuned E5", "Qwen QLoRA")


def main() -> None:
    semantic = load_json_object(DATA / "model_results/comparison.preflight.v1.json")
    system = load_json_object(DATA / "offloading/comparison.paired_20261202.json")
    OUT.mkdir(parents=True, exist_ok=True)
    x = np.arange(4)
    fig, ax = plt.subplots(figsize=(8, 4.4))
    for offset, metric, label, color in (
        (-0.19, "macro_f1_across_fields", "Macro-F1", "#245b93"),
        (0.19, "exact_record_accuracy", "Tam doğru görev", "#e4a33b"),
    ):
        semantic_values = [
            100 * semantic["methods"][name]["metrics"][metric] for name in NAMES
        ]
        bars = ax.bar(x + offset, semantic_values, width=0.38, label=label, color=color)
        ax.bar_label(bars, fmt="%.1f", padding=3, fontsize=9)
    ax.set(xticks=x, xticklabels=LABELS, ylim=(0, 106), ylabel="Puan (%)")
    ax.set_title("Aynı 4.311 eğitim kaydı; 59 insan referanslı geliştirme görevi")
    ax.legend(loc="lower right")
    ax.grid(axis="y", alpha=0.2)
    ax.set_axisbelow(True)
    fig.tight_layout()
    fig.savefig(OUT / "preflight_semantic_20261202.png", dpi=180)
    plt.close(fig)
    fig, axes = plt.subplots(1, 2, figsize=(10, 4.3), sharey=True)
    for ax, noise, title in zip(
        axes, ("0.0", "0.5"), ("Temiz önizleme", "Gürültülü önizleme"), strict=True
    ):
        rows = system["regimes"][noise]["rows"]
        for offset, prefix, label, color in (
            (-0.19, "greedy", "Greedy", "#245b93"),
            (0.19, "ppo_semantic", "PPO", "#e4a33b"),
        ):
            metrics = [rows[f"{prefix}[{name}]"]["success_rate"] for name in NAMES]
            values = np.array([100 * m["mean"] for m in metrics])
            limits = np.array(
                [[100 * m["ci95"][0], 100 * m["ci95"][1]] for m in metrics]
            )
            ax.bar(
                x + offset,
                values,
                width=0.38,
                label=label,
                color=color,
                yerr=np.maximum(
                    0, np.vstack([values - limits[:, 0], limits[:, 1] - values])
                ),
                capsize=3,
            )
        ax.set(xticks=x, xticklabels=LABELS, ylim=(0, 103), title=title)
        ax.tick_params(axis="x", labelrotation=20)
        ax.grid(axis="y", alpha=0.2)
        ax.set_axisbelow(True)
    axes[0].set_ylabel("Başarılı görev (%)")
    axes[1].legend(loc="lower right")
    fig.suptitle("Aynı fizik ve PPO ağırlıkları: 5 eğitim tekrarı, 60 bölüm")
    fig.tight_layout()
    fig.savefig(OUT / "preflight_offloading_20261202.png", dpi=180)
    plt.close(fig)
    print("Built the two current development-comparison figures.")


if __name__ == "__main__":
    main()
