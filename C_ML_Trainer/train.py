"""
train.py — C_ML_Trainer
Pipeline principal de treinamento do classificador multi-label de erros em C.

Uso:
    python train.py
"""

import os
import joblib
import numpy as np
from sklearn.multioutput import MultiOutputClassifier
from sklearn.svm import LinearSVC
from sklearn.model_selection import StratifiedKFold
from sklearn.metrics import f1_score

from preprocess import load_data, build_features, ALL_LABELS
from evaluate import print_and_save_report, plot_confusion_matrices, plot_label_distribution

MODELS_DIR = "models"
os.makedirs(MODELS_DIR, exist_ok=True)
MODEL_PATH = os.path.join(MODELS_DIR, "classifier.joblib")


# =====================================================
# CROSS-VALIDATION MULTI-LABEL
# =====================================================

def cross_validate_multilabel(X, Y, label_names, n_splits=5):
    """Realiza cross-validation por label (StratifiedKFold na label mais frequente)."""
    print(f"\n[train] Iniciando cross-validation ({n_splits} folds)...\n")

    # Usa a label com mais amostras positivas como base para stratify
    dominant_label = np.argmax(Y.sum(axis=0))
    skf = StratifiedKFold(n_splits=n_splits, shuffle=True, random_state=42)

    fold_f1s = []
    Y_true_all = np.zeros_like(Y)
    Y_pred_all = np.zeros_like(Y)

    for fold, (train_idx, val_idx) in enumerate(skf.split(X, Y[:, dominant_label]), 1):
        X_train, X_val = X[train_idx], X[val_idx]
        Y_train, Y_val = Y[train_idx], Y[val_idx]

        model = MultiOutputClassifier(
            LinearSVC(class_weight="balanced", max_iter=2000, C=1.0),
            n_jobs=-1,
        )
        model.fit(X_train, Y_train)
        Y_pred = model.predict(X_val)

        f1 = f1_score(Y_val, Y_pred, average="macro", zero_division=0)
        fold_f1s.append(f1)

        Y_true_all[val_idx] = Y_val
        Y_pred_all[val_idx] = Y_pred

        print(f"  Fold {fold}/{n_splits} — F1-macro: {f1:.4f}")

    mean_f1 = np.mean(fold_f1s)
    std_f1  = np.std(fold_f1s)
    print(f"\n[train] F1-macro médio: {mean_f1:.4f} ± {std_f1:.4f}")

    return Y_true_all, Y_pred_all, mean_f1


# =====================================================
# TREINO FINAL NO DATASET COMPLETO
# =====================================================

def train_final_model(X, Y):
    """Treina o modelo final em todo o dataset e salva em disco."""
    print("\n[train] Treinando modelo final em todo o dataset...")

    model = MultiOutputClassifier(
        LinearSVC(class_weight="balanced", max_iter=2000, C=1.0),
        n_jobs=-1,
    )
    model.fit(X, Y)
    print("[train] Modelo treinado com sucesso.")
    return model


# =====================================================
# EXECUÇÃO PRINCIPAL
# =====================================================

if __name__ == "__main__":
    print("=" * 60)
    print("C Error Classifier — Pipeline de Treinamento")
    print("=" * 60)

    # 1. Carregar e pré-processar dados
    texts, label_lists, df = load_data()
    X, Y, vectorizer, mlb = build_features(texts, label_lists, fit=True)

    print(f"\n[train] Shape de X: {X.shape}")
    print(f"[train] Shape de Y: {Y.shape}")
    print(f"[train] Labels: {mlb.classes_.tolist()}")

    # 2. Gráfico de distribuição de labels
    plot_label_distribution(Y, list(mlb.classes_))

    # 3. Cross-validation
    Y_true_cv, Y_pred_cv, mean_f1 = cross_validate_multilabel(X, Y, list(mlb.classes_))

    # 4. Relatório e matrizes de confusão (sobre folds de validação)
    print("\n[train] Gerando relatórios de avaliação...")
    print_and_save_report(Y_true_cv, Y_pred_cv, list(mlb.classes_))
    plot_confusion_matrices(Y_true_cv, Y_pred_cv, list(mlb.classes_))

    # 5. Treino final e salvamento
    model = train_final_model(X, Y)
    joblib.dump(
        {"model": model, "vectorizer": vectorizer, "mlb": mlb},
        MODEL_PATH,
    )
    print(f"\n[train] Modelo salvo em: {MODEL_PATH}")

    print("\n" + "=" * 60)
    print(f"Treinamento concluído! F1-macro médio: {mean_f1:.4f}")
    print("Relatórios em: reports/")
    print("=" * 60)
