"""ONNX dynamic quantization (INT8) + validation + benchmark.

Для production-модели (NN на UCI). Динамическая INT8-квантизация весов (onnxruntime).
Re-export с фиксированным batch=1 и dynamo=False (legacy exporter) — для совместимости
квантизатора. Метрики до/после (размер, max_diff, prediction match, speedup).

Артефакты: model/credit_model_fixed.onnx, model/credit_model_int8.onnx.
"""
import json
import os
import sys
import time

import numpy as np
import onnxruntime as ort
import torch

sys.path.insert(0, os.path.dirname(__file__))
from data import MODEL_DIR
from train import CreditScoringNN


def _input_dim():
    spec = json.loads((MODEL_DIR / "feature_spec.json").read_text(encoding="utf-8"))
    return spec["input_dim"]


def export_fixed_batch(onnx_path, batch_size=1):
    """Re-export ONNX с фиксированным batch (legacy exporter) для квантизации."""
    input_dim = _input_dim()
    model = CreditScoringNN(input_dim=input_dim)
    model.load_state_dict(
        torch.load(MODEL_DIR / "credit_model.pt", map_location="cpu", weights_only=True)
    )
    model.eval()
    dummy = torch.randn(batch_size, input_dim)
    torch.onnx.export(
        model,
        dummy,
        str(onnx_path),
        input_names=["features"],
        output_names=["probabilities"],
        opset_version=17,
        dynamo=False,
    )
    print(f"Re-exported ONNX (fixed batch={batch_size}): {os.path.getsize(onnx_path)} bytes")


def quantize(onnx_path, output_path):
    from onnxruntime.quantization import QuantType, quantize_dynamic

    quantize_dynamic(str(onnx_path), str(output_path), weight_type=QuantType.QInt8)
    size_orig = os.path.getsize(onnx_path)
    size_quant = os.path.getsize(output_path)
    print(f"Quantization: {size_orig} -> {size_quant} bytes ({size_quant / size_orig:.1%})")


def validate_quantized(orig_path, quant_path, n_test=1000):
    input_dim = _input_dim()
    session_orig = ort.InferenceSession(str(orig_path), providers=["CPUExecutionProvider"])
    session_quant = ort.InferenceSession(str(quant_path), providers=["CPUExecutionProvider"])
    input_name = session_orig.get_inputs()[0].name

    np.random.seed(42)
    max_diff = 0.0
    sum_diff = 0.0
    match_count = 0
    for i in range(n_test):
        test_input = np.random.randn(1, input_dim).astype(np.float32)
        out_orig = session_orig.run(None, {input_name: test_input})[0]
        out_quant = session_quant.run(None, {input_name: test_input})[0]
        diff = np.abs(out_orig - out_quant)
        max_diff = max(max_diff, float(np.max(diff)))
        sum_diff += float(np.mean(diff))
        if int(out_orig.argmax()) == int(out_quant.argmax()):
            match_count += 1

    mean_diff = sum_diff / n_test
    accuracy_match = match_count / n_test
    print(f"Quantized validation: n={n_test} (batch=1)")
    print(f"  max_diff={max_diff:.6f}, mean_diff={mean_diff:.6f}")
    print(f"  Prediction match: {accuracy_match:.4f} ({accuracy_match * 100:.1f}%)")
    return max_diff, accuracy_match


def benchmark_quantized(orig_path, quant_path, n_runs=200):
    input_dim = _input_dim()
    session_orig = ort.InferenceSession(str(orig_path), providers=["CPUExecutionProvider"])
    session_quant = ort.InferenceSession(str(quant_path), providers=["CPUExecutionProvider"])
    input_name = session_orig.get_inputs()[0].name
    data = np.random.randn(1, input_dim).astype(np.float32)

    start = time.perf_counter()
    for _ in range(n_runs):
        session_orig.run(None, {input_name: data})
    fp32_ms = (time.perf_counter() - start) / n_runs * 1000

    start = time.perf_counter()
    for _ in range(n_runs):
        session_quant.run(None, {input_name: data})
    int8_ms = (time.perf_counter() - start) / n_runs * 1000

    speedup = fp32_ms / int8_ms if int8_ms > 0 else float("inf")
    print(f"\nBatch=1, n_runs={n_runs}: FP32 {fp32_ms:.3f} ms | INT8 {int8_ms:.3f} ms | Speedup {speedup:.2f}x")


if __name__ == "__main__":
    fixed_path = MODEL_DIR / "credit_model_fixed.onnx"
    quant_path = MODEL_DIR / "credit_model_int8.onnx"

    print("=== Re-export ONNX (fixed batch=1 for quantization) ===")
    export_fixed_batch(fixed_path)
    print("\n=== Quantization (Dynamic INT8) ===")
    quantize(fixed_path, quant_path)
    print("\n=== Validating Quantized Model ===")
    validate_quantized(fixed_path, quant_path)
    print("\n=== Benchmark: FP32 vs INT8 ===")
    benchmark_quantized(fixed_path, quant_path)
