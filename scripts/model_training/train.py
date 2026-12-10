"""Обучение NN-модели кредитного скоринга (PyTorch) на UCI Credit Card.

Production-модель по ТЗ Э1 («создать NN, конвертировать в ONNX»). База данных/признаков —
из 3 сем pd-pipeline (data.py + feature_engineering.py + pipeline.py). GB (gb_grid) —
baseline, см. train_baseline.py.

Архитектура — как в бэкапе: Linear+ReLU+Dropout, без BatchNorm (совместимость с ONNX
quantization). Выход — softmax по 2 классам (0/1 дефолт).

Запуск:
    python scripts/model_training/train.py            # полный датасет UCI
    python scripts/model_training/train.py --subsample # подвыборка 5k (быстро)
    python scripts/model_training/train.py --data-path /data/new_batch.csv  # новые данные (Airflow)

Артефакты в model/:
    credit_model.pt       — веса NN (state_dict)
    scaler_mean.npy       — среднее StandardScaler (для инференса)
    scaler_scale.npy      — STD StandardScaler (для инференса)
    feature_spec.json     — порядок признаков + one-hot колонки (для serve/ONNX)
    metrics.csv           — метрики test (roc_auc/precision/recall/f1)
"""
import argparse
import json
import os
import sys

import numpy as np
import pandas as pd
import torch
import torch.nn as nn
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler
from torch.utils.data import DataLoader, TensorDataset

sys.path.insert(0, os.path.dirname(__file__))
from data import MODEL_DIR, TARGET, clean, load_raw
from feature_engineering import build_features
from pipeline import build_matrix, onehot_cols_for, score_model


class CreditScoringNN(nn.Module):
    """NN без BatchNorm (для совместимости с ONNX dynamic quantization)."""

    def __init__(self, input_dim, hidden_dims=(64, 32, 16), dropout=0.3):
        super().__init__()
        layers = []
        prev = input_dim
        for h in hidden_dims:
            layers += [nn.Linear(prev, h), nn.ReLU(), nn.Dropout(dropout)]
            prev = h
        layers.append(nn.Linear(prev, 2))
        self.net = nn.Sequential(*layers)

    def forward(self, x):
        return torch.softmax(self.net(x), dim=1)


def prepare_data(data_path=None):
    df = clean(load_raw(data_path) if data_path else load_raw())
    df = build_features(df)  # создаёт age_group + инженерные признаки (нужны для onehot_cols_for)
    onehot_cols = onehot_cols_for(df)
    X = build_matrix(df, onehot_cols).astype(np.float32)
    y = df[TARGET].astype(np.int64).values
    return X, y, onehot_cols, list(X.columns)


def train(n_epochs=60, lr=1e-3, batch_size=256, seed=42, data_path=None):
    torch.manual_seed(seed)
    np.random.seed(seed)
    X, y, onehot_cols, feature_names = prepare_data(data_path)

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, stratify=y, random_state=seed
    )

    scaler = StandardScaler()
    X_train_s = scaler.fit_transform(X_train).astype(np.float32)
    X_test_s = scaler.transform(X_test).astype(np.float32)

    model = CreditScoringNN(input_dim=X_train_s.shape[1])
    criterion = nn.CrossEntropyLoss()
    optimizer = torch.optim.Adam(model.parameters(), lr=lr)

    train_ds = TensorDataset(torch.from_numpy(X_train_s), torch.from_numpy(y_train))
    train_dl = DataLoader(train_ds, batch_size=batch_size, shuffle=True)

    model.train()
    for epoch in range(n_epochs):
        total = 0.0
        for xb, yb in train_dl:
            optimizer.zero_grad()
            loss = criterion(model(xb), yb)
            loss.backward()
            optimizer.step()
            total += loss.item()
        if (epoch + 1) % 10 == 0:
            print(f"Epoch {epoch + 1}/{n_epochs}, loss={total / len(train_dl):.4f}")

    model.eval()
    with torch.no_grad():
        probs = model(torch.from_numpy(X_test_s)).numpy()
    y_prob = probs[:, 1]
    y_pred = probs.argmax(axis=1)
    metrics = score_model(np.asarray(y_test), y_pred, y_prob)
    print(
        f"test: ROC-AUC {metrics['roc_auc']:.4f} | P {metrics['precision']:.4f} | "
        f"R {metrics['recall']:.4f} | F1 {metrics['f1']:.4f}"
    )

    MODEL_DIR.mkdir(parents=True, exist_ok=True)
    torch.save(model.state_dict(), MODEL_DIR / "credit_model.pt")
    np.save(MODEL_DIR / "scaler_mean.npy", scaler.mean_)
    np.save(MODEL_DIR / "scaler_scale.npy", scaler.scale_)

    feature_spec = {
        "target": TARGET,
        "model_type": "nn_pytorch",
        "onehot_columns": onehot_cols,
        "feature_order": feature_names,
        "n_features": int(X.shape[1]),
        "input_dim": int(X_train_s.shape[1]),
    }
    with open(MODEL_DIR / "feature_spec.json", "w", encoding="utf-8") as f:
        json.dump(feature_spec, f, indent=2, ensure_ascii=False)

    pd.DataFrame([{"experiment": "nn_pytorch", **metrics}]).to_csv(
        MODEL_DIR / "metrics.csv", index=False
    )
    print(f"артефакты -> {MODEL_DIR}: credit_model.pt, scaler_*.npy, feature_spec.json, metrics.csv")
    return 0


def main(argv=None):
    parser = argparse.ArgumentParser(description="Обучение NN на UCI Credit Card")
    parser.add_argument("--subsample", action="store_true", help="подвыборка 5k (быстрый прогон)")
    parser.add_argument("--data-path", type=str, default=None, help="путь к CSV/parquet с новыми данными (по умолчанию UCI из data/)")
    args = parser.parse_args(argv)
    if args.subsample:
        import data as _d

        _orig = _d.load_raw

        def _sub():
            return _orig().sample(5000, random_state=42)

        _d.load_raw = _sub
    return train(data_path=args.data_path)


if __name__ == "__main__":
    sys.exit(main())
