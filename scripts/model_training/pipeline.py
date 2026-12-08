"""GB-модель кредитного скоринга (база из 3 сем pd-pipeline) + подготовка числовой матрицы.

ONNX-совместимый вариант: one-hot кодирование категориальных признаков делается в
data-prep (до модели), модель — чисто числовой GradientBoostingClassifier. Это
позволяет конвертировать в ONNX через onnxmltools без кастомных шагов (FunctionTransformer).

Матрица признаков: базовые числовые (LIMIT_BAL, AGE) + 16 инженерных
(см. feature_engineering.py) + one-hot категориальных (SEX, EDUCATION, MARRIAGE, age_group).
"""
import numpy as np
import pandas as pd
from sklearn.ensemble import GradientBoostingClassifier
from sklearn.metrics import f1_score, precision_score, recall_score, roc_auc_score
from sklearn.model_selection import GridSearchCV

from data import NUMERIC_BASE
from feature_engineering import FEATURED_COLS, build_features

ENGINEERED_NUMERIC = [c for c in FEATURED_COLS if c != "age_group"]
NUMERIC_FEATURES = NUMERIC_BASE + ENGINEERED_NUMERIC
CAT_FEATURES = ["SEX", "EDUCATION", "MARRIAGE", "age_group"]

# Сетка подбора — как в pd-pipeline (gb_grid)
PARAM_GRID = {
    "n_estimators": [100, 200],
    "learning_rate": [0.05, 0.1],
    "max_depth": [2, 3],
}


def onehot_cols_for(df):
    """Определяет one-hot колонки по отсортированным уникальным значениям категориальных."""
    cols = []
    for col in CAT_FEATURES:
        for c in sorted(df[col].dropna().unique()):
            cols.append(f"{col}=={int(c)}")
    return cols


def build_matrix(df, onehot_cols=None):
    """Числовая матрица признаков: базовые + инженерные + one-hot категориальных.

    onehot_cols — фиксированный список (для консистентности train/serve).
    Если не задан — выводится из данных.
    """
    df = build_features(df)
    X = df[NUMERIC_FEATURES].copy()
    if onehot_cols is None:
        onehot_cols = onehot_cols_for(df)
    for oc in onehot_cols:
        col, val = oc.split("==")
        X[oc] = (df[col] == int(val)).astype(int)
    return X


def make_model(**params):
    return GradientBoostingClassifier(random_state=42, **params)


def score_model(y_true, y_pred, y_prob):
    return {
        "roc_auc": float(roc_auc_score(y_true, y_prob)),
        "precision": float(precision_score(y_true, y_pred, zero_division=0)),
        "recall": float(recall_score(y_true, y_pred, zero_division=0)),
        "f1": float(f1_score(y_true, y_pred, zero_division=0)),
    }


def train_gb(X_train, y_train, X_test, y_test, cv=5):
    """GridSearchCV по GB; возвращает (best_model, metrics_test, cv_roc_auc)."""
    search = GridSearchCV(
        make_model(), PARAM_GRID, scoring="roc_auc", cv=cv, n_jobs=2, refit=True
    )
    search.fit(X_train, y_train)
    best = search.best_estimator_
    y_pred = best.predict(X_test)
    y_prob = best.predict_proba(X_test)[:, 1]
    metrics = score_model(np.asarray(y_test), y_pred, y_prob)
    return best, metrics, float(search.best_score_)
