"""Feature preparation для API кредитного скоринга (reuse из 3 сем pd-pipeline).

Сервис принимает СЫРЫЕ признаки UCI, сам считает инженерные признаки + one-hot +
масштабирование (как при обучении, см. scripts/model_training/). Выход —
масштабированная матрица для ONNX-модели.

Логика feature engineering — копия из scripts/model_training/feature_engineering.py
и pipeline.py (без изменений, чтобы train/serve были консистентны).
"""
import json
import os
from pathlib import Path

import numpy as np
import pandas as pd

MODEL_DIR = Path(os.getenv("MODEL_DIR", "model"))

TARGET = "default.payment.next.month"
PAY_COLS = ["PAY_0", "PAY_2", "PAY_3", "PAY_4", "PAY_5", "PAY_6"]
BILL_COLS = [f"BILL_AMT{i}" for i in range(1, 7)]
PAYAMT_COLS = [f"PAY_AMT{i}" for i in range(1, 7)]
CATEGORICAL_COLS = ["SEX", "EDUCATION", "MARRIAGE"]
NUMERIC_BASE = ["LIMIT_BAL", "AGE"]

# Сырые признаки, которые принимает API (без ID и таргета)
RAW_INPUT_COLS = NUMERIC_BASE + CATEGORICAL_COLS + PAY_COLS + BILL_COLS + PAYAMT_COLS


def _consecutive_late(pay):
    vals = pay.values
    out = np.zeros(vals.shape[0], dtype=int)
    for i in range(vals.shape[0]):
        c = 0
        for j in range(vals.shape[1]):
            if vals[i, j] > 0:
                c += 1
            else:
                break
        out[i] = c
    return pd.Series(out, index=pay.index, name="pay_consec_late")


def build_features(df):
    df = df.copy()
    pay = df[PAY_COLS]
    df["pay_max_status"] = pay.max(axis=1)
    df["pay_min_status"] = pay.min(axis=1)
    df["pay_mean_status"] = pay.mean(axis=1)
    df["pay_std_status"] = pay.std(axis=1).fillna(0.0)
    df["pay_num_late"] = (pay > 0).sum(axis=1)
    df["pay_num_severe"] = (pay >= 2).sum(axis=1)
    df["pay_num_norecord"] = (pay == -2).sum(axis=1)
    df["pay_trend"] = df["PAY_0"] - df["PAY_6"]
    df["pay_consec_late"] = _consecutive_late(pay)

    bill = df[BILL_COLS]
    payamt = df[PAYAMT_COLS]
    df["bill_mean"] = bill.mean(axis=1)
    df["bill_max"] = bill.max(axis=1)
    df["bill_trend"] = df["BILL_AMT1"] - df["BILL_AMT6"]
    df["payamt_mean"] = payamt.mean(axis=1)
    df["payamt_max"] = payamt.max(axis=1)
    df["pay_to_bill"] = np.where(df["BILL_AMT1"] > 0, df["PAY_AMT1"] / df["BILL_AMT1"], 0.0)
    df["age_group"] = pd.cut(
        df["AGE"], bins=[0, 25, 35, 45, 55, 200], labels=[0, 1, 2, 3, 4]
    ).astype(int)
    df["limit_bal_log"] = np.log1p(df["LIMIT_BAL"].clip(lower=0))
    return df


FEATURED_COLS = [
    "pay_max_status", "pay_min_status", "pay_mean_status", "pay_std_status",
    "pay_num_late", "pay_num_severe", "pay_num_norecord", "pay_trend",
    "pay_consec_late", "bill_mean", "bill_max", "bill_trend",
    "payamt_mean", "payamt_max", "pay_to_bill", "age_group", "limit_bal_log",
]

ENGINEERED_NUMERIC = [c for c in FEATURED_COLS if c != "age_group"]
NUMERIC_FEATURES = NUMERIC_BASE + ENGINEERED_NUMERIC
CAT_FEATURES = ["SEX", "EDUCATION", "MARRIAGE", "age_group"]


def onehot_cols_for(df):
    cols = []
    for col in CAT_FEATURES:
        for c in sorted(df[col].dropna().unique()):
            cols.append(f"{col}=={int(c)}")
    return cols


def build_matrix(df, onehot_cols):
    df = build_features(df)
    X = df[NUMERIC_FEATURES].copy()
    for oc in onehot_cols:
        col, val = oc.split("==")
        X[oc] = (df[col] == int(val)).astype(int)
    return X


_spec = None


def _load_spec():
    global _spec
    if _spec is None:
        spec = json.loads((MODEL_DIR / "feature_spec.json").read_text(encoding="utf-8"))
        _spec = {
            "onehot_cols": spec["onehot_columns"],
            "feature_order": spec["feature_order"],
            "mean": np.load(MODEL_DIR / "scaler_mean.npy"),
            "scale": np.load(MODEL_DIR / "scaler_scale.npy"),
        }
    return _spec


def prepare(raw_records):
    """raw_records: list[dict] сырых признаков UCI -> масштабированная матрица (np.float32)."""
    spec = _load_spec()
    df = pd.DataFrame(raw_records)
    missing = [c for c in RAW_INPUT_COLS if c not in df.columns]
    if missing:
        raise ValueError(f"Не хватает признаков: {missing}")
    X = build_matrix(df, spec["onehot_cols"]).to_numpy(dtype=np.float32)
    X = (X - spec["mean"]) / spec["scale"]
    return X.astype(np.float32)
