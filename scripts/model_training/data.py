"""Загрузка и очистка UCI Credit Card данных.

База — из 3 семестра (pd-pipeline): тот же датасет, та же очистка, те же константы.
Путь к данным — относительно корня проекта credit-scoring-mlops/.
"""
from pathlib import Path

import pandas as pd

BASE_DIR = Path(__file__).resolve().parents[2]  # credit-scoring-mlops/
DATA_DIR = BASE_DIR / "data"
RAW_CSV = DATA_DIR / "UCI_Credit_Card.csv"
MODEL_DIR = BASE_DIR / "model"

TARGET = "default.payment.next.month"

# Статусы оплаты: от свежей (PAY_0) к старой (PAY_6); PAY_1 в датасете отсутствует
PAY_COLS = ["PAY_0", "PAY_2", "PAY_3", "PAY_4", "PAY_5", "PAY_6"]
BILL_COLS = [f"BILL_AMT{i}" for i in range(1, 7)]
PAYAMT_COLS = [f"PAY_AMT{i}" for i in range(1, 7)]
CATEGORICAL_COLS = ["SEX", "EDUCATION", "MARRIAGE"]
NUMERIC_BASE = ["LIMIT_BAL", "AGE"]


def load_raw(path=RAW_CSV):
    """Читает исходные данные (CSV или parquet)."""
    path = str(path)
    if path.endswith(".parquet"):
        return pd.read_parquet(path)
    return pd.read_csv(path)


def clean(df):
    """Первичная очистка: убирает ID и строки с пропусками, проверяет бинарность таргета."""
    df = df.drop(columns=["ID"], errors="ignore").copy()
    df = df.dropna()
    bad = df[~df[TARGET].isin([0, 1])]
    if len(bad):
        raise ValueError(f"Таргет {TARGET} содержит небинарные значения: {bad[TARGET].unique()}")
    return df
