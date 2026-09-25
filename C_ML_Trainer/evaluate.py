"""
evaluate.py — C_ML_Trainer
Gera relatório de classificação e matriz de confusão por label.
"""

import os

import matplotlib.pyplot as plt
import numpy as np
import seaborn as sns
from sklearn.metrics import classification_report, f1_score

from preprocess import ALL_LABELS

REPORTS_DIR = "reports"
os.makedirs(REPORTS_DIR, exist_ok=True)


def print_and_save_report(Y_true: np.ndarray, Y_pred: np.ndarray, label_names: list[str]):
    """Gera e salva o relatório de classificação por label."""
    report = classification_report(
        Y_true,
        Y_pred,
        target_names=label_names,
        zero_division=0,
    )

    f1_macro = f1_score(Y_true, Y_pred, average="macro", zero_division=0)
    f1_micro = f1_score(Y_true, Y_pred, average="micro", zero_division=0)

    sep = "=" * 60
    full_report = (
        f"{sep}\n"
        f"RELATÓRIO DE CLASSIFICAÇÃO — C Error Classifier\n"
        f"{sep}\n\n"
        + report
        + f"\nF1-Score Macro:  {f1_macro:.4f}"
        + f"\nF1-Score Micro:  {f1_micro:.4f}\n"
    )

    path = os.path.join(REPORTS_DIR, "classification_report.txt")
    with open(path, "w", encoding="utf-8") as f:
        f.write(full_report)

    print(full_report)
    print(f"[evaluate] Relatório salvo em: {path}")
    return f1_macro


def plot_confusion_matrices(Y_true: np.ndarray, Y_pred: np.ndarray, label_names: list[str]):
    """Gera uma matriz de confusão binária por label (1 subplot por classe)."""
    n = len(label_names)
    cols = 4
    rows = (n + cols - 1) // cols

    fig, axes = plt.subplots(rows, cols, figsize=(cols * 4, rows * 3.5))
    axes = axes.flatten()

    for i, label in enumerate(label_names):
        y_t = Y_true[:, i]
        y_p = Y_pred[:, i]

        cm = np.array([
            [((y_t == 0) & (y_p == 0)).sum(), ((y_t == 0) & (y_p == 1)).sum()],
            [((y_t == 1) & (y_p == 0)).sum(), ((y_t == 1) & (y_p == 1)).sum()],
        ])

        sns.heatmap(
            cm,
            annot=True,
            fmt="d",
            cmap="Blues",
            ax=axes[i],
            xticklabels=["Pred: Não", "Pred: Sim"],
            yticklabels=["Real: Não", "Real: Sim"],
            cbar=False,
        )
        # Quebra o nome longo para caber no título
        title = label.replace("_", " ").title()
        axes[i].set_title(title, fontsize=8, pad=4)

    # Esconde subplots extras
    for j in range(n, len(axes)):
        axes[j].set_visible(False)

    fig.suptitle("Matrizes de Confusão por Classe de Erro", fontsize=13, fontweight="bold")
    plt.tight_layout()

    path = os.path.join(REPORTS_DIR, "confusion_matrix.png")
    plt.savefig(path, dpi=120, bbox_inches="tight")
    plt.close()
    print(f"[evaluate] Matriz de confusão salva em: {path}")


def plot_label_distribution(Y_true: np.ndarray, label_names: list[str]):
    """Salva um gráfico de barras com a distribuição de labels no dataset."""
    counts = Y_true.sum(axis=0)

    fig, ax = plt.subplots(figsize=(10, 5))
    bars = ax.barh(label_names, counts, color=sns.color_palette("muted", len(label_names)))
    ax.set_xlabel("Número de amostras")
    ax.set_title("Distribuição de Classes no Dataset", fontweight="bold")
    ax.bar_label(bars, padding=3)
    plt.tight_layout()

    path = os.path.join(REPORTS_DIR, "label_distribution.png")
    plt.savefig(path, dpi=120, bbox_inches="tight")
    plt.close()
    print(f"[evaluate] Distribuição de labels salva em: {path}")
