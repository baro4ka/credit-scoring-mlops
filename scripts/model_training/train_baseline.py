"""Baseline: GB-модель (gb_grid) из 3 сем pd-pipeline на UCI Credit Card.

НЕ production-модель (production = NN, см. train.py). Точка отсчёта качества:
ROC-AUC ~0.7761. Метрики сохраняются в gb_baseline_metrics.csv для отчёта.

Запуск:
    python scripts/model_training/train_baseline.py            # полный датасет, cv=5
    python scripts/model_training/train_baseline.py --subsample # подвыборка 5k, cv=3

Артефакты в model/:
    gb_model.joblib          — обученная GB-модель
    gb_baseline_metrics.csv  — метрики baseline (roc_auc/precision/recall/f1 + cv_roc_auc)
"""
import argparse
import os
import sys

import joblib
import pandas as pd
from sklearn.model_selection import train_test_split

sys.path.insert(0, os.path.dirname(__file__))
from data import MODEL_DIR, TARGET, clean, load_raw
from feature_engineering import build_features
from pipeline import build_matrix, onehot_cols_for, train_gb


def main(argv=None):
    parser = argparse.ArgumentParser(description="Baseline GB (gb_grid) на UCI Credit Card")
    parser.add_argument("--subsample", action="store_true", help="подвыборка 5k (быстрый прогон)")
    args = parser.parse_args(argv)

    df = clean(load_raw())
    if args.subsample:
        df = df.sample(5000, random_state=42)

    df = build_features(df)
    onehot_cols = onehot_cols_for(df)
    X = build_matrix(df, onehot_cols)
    y = df[TARGET]

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42, stratify=y
    )
    print(f"выборки: train={len(X_train)} test={len(X_test)} признаков={X.shape[1]}")

    model, metrics, cv_auc = train_gb(
        X_train, y_train, X_test, y_test, cv=3 if args.subsample else 5
    )
    print(
        f"baseline GB: ROC-AUC {metrics['roc_auc']:.4f} | P {metrics['precision']:.4f} | "
        f"R {metrics['recall']:.4f} | F1 {metrics['f1']:.4f} | cv_roc_auc {cv_auc:.4f}"
    )

    MODEL_DIR.mkdir(parents=True, exist_ok=True)
    joblib.dump(model, MODEL_DIR / "gb_model.joblib")
    pd.DataFrame([{"experiment": "gb_grid_baseline", "cv_roc_auc": cv_auc, **metrics}]).to_csv(
        MODEL_DIR / "gb_baseline_metrics.csv", index=False
    )
    print(f"baseline артефакты -> {MODEL_DIR}: gb_model.joblib, gb_baseline_metrics.csv")
    return 0


if __name__ == "__main__":
    sys.exit(main())
