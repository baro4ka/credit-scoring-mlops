"""Convert PyTorch credit scoring NN to ONNX + validate + benchmark CPU.

Production-модель (NN на UCI, см. train.py). Экспорт через torch.onnx.export
(без skl2onnx — NN конвертируется чисто, в отличие от tree-моделей). Вход ONNX —
масштабированные признаки (StandardScaler, как при обучении).

Артефакты: model/credit_model.onnx (+ .data при внешнем хранении весов).
"""
import json
import os
import sys
import time

import numpy as np
import onnxruntime as ort
import torch

sys.path.insert(0, os.path.dirname(__file__))
from data import MODEL_DIR, clean, load_raw
from feature_engineering import build_features
from pipeline import build_matrix, onehot_cols_for
from train import CreditScoringNN


def _load_model():
    spec = json.loads((MODEL_DIR / "feature_spec.json").read_text(encoding="utf-8"))
    input_dim = spec["input_dim"]
    model = CreditScoringNN(input_dim=input_dim)
    model.load_state_dict(
        torch.load(MODEL_DIR / "credit_model.pt", map_location="cpu", weights_only=True)
    )
    model.eval()
    return model, spec


def _scaled_uci(n=1000):
    """Масштабированные признаки UCI (как при обучении) — для валидации."""
    df = clean(load_raw())
    df = build_features(df)
    onehot_cols = onehot_cols_for(df)
    X = build_matrix(df, onehot_cols).to_numpy(dtype=np.float32)
    mean = np.load(MODEL_DIR / "scaler_mean.npy")
    scale = np.load(MODEL_DIR / "scaler_scale.npy")
    return ((X - mean) / scale).astype(np.float32)[:n]


def convert_to_onnx(output_path, input_dim):
    model, _ = _load_model()
    dummy = torch.randn(1, input_dim)
    torch.onnx.export(
        model,
        dummy,
        output_path,
        input_names=["features"],
        output_names=["probabilities"],
        dynamic_axes={"features": {0: "batch_size"}, "probabilities": {0: "batch_size"}},
        opset_version=18,
    )
    print(f"ONNX saved to {output_path} ({os.path.getsize(output_path)} bytes)")


def validate_onnx(onnx_path, n_test=1000):
    model, _ = _load_model()
    session = ort.InferenceSession(str(onnx_path), providers=["CPUExecutionProvider"])
    input_name = session.get_inputs()[0].name
    test_input = _scaled_uci(n_test)
    with torch.no_grad():
        torch_out = model(torch.from_numpy(test_input)).numpy()
    onnx_out = session.run(None, {input_name: test_input})[0]
    max_diff = float(np.max(np.abs(torch_out - onnx_out)))
    mean_diff = float(np.mean(np.abs(torch_out - onnx_out)))
    print(f"Validation: n={n_test}, max_diff={max_diff:.2e}, mean_diff={mean_diff:.2e}")
    if max_diff > 1e-4:
        raise ValueError(f"ONNX validation FAILED: max_diff={max_diff} > 1e-4")
    print("ONNX validation PASSED")
    return max_diff


def benchmark_cpu(onnx_path, batch_sizes=(1, 10, 100, 1000), n_runs=100):
    model, spec = _load_model()
    input_dim = spec["input_dim"]
    session = ort.InferenceSession(str(onnx_path), providers=["CPUExecutionProvider"])
    input_name = session.get_inputs()[0].name
    print(f"\n{'Batch':>6} | {'PyTorch (ms)':>12} | {'ONNX (ms)':>10} | {'Speedup':>8}")
    print("-" * 50)
    for bs in batch_sizes:
        data = np.random.randn(bs, input_dim).astype(np.float32)
        torch_data = torch.from_numpy(data)
        start = time.perf_counter()
        for _ in range(n_runs):
            with torch.no_grad():
                model(torch_data)
        torch_ms = (time.perf_counter() - start) / n_runs * 1000
        start = time.perf_counter()
        for _ in range(n_runs):
            session.run(None, {input_name: data})
        onnx_ms = (time.perf_counter() - start) / n_runs * 1000
        speedup = torch_ms / onnx_ms if onnx_ms > 0 else float("inf")
        print(f"{bs:>6} | {torch_ms:>12.3f} | {onnx_ms:>10.3f} | {speedup:>7.2f}x")


if __name__ == "__main__":
    spec = json.loads((MODEL_DIR / "feature_spec.json").read_text(encoding="utf-8"))
    input_dim = spec["input_dim"]
    onnx_path = MODEL_DIR / "credit_model.onnx"
    print("=== Converting to ONNX ===")
    convert_to_onnx(onnx_path, input_dim)
    print("\n=== Validating ===")
    validate_onnx(onnx_path)
    print("\n=== Benchmark (CPU) ===")
    benchmark_cpu(onnx_path)
