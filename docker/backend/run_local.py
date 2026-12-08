"""Локальный запуск API (без Docker): uvicorn на :8000.

Модельные артефакты берутся из <project>/model/ (ONNX + scaler + feature_spec).
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))  # docker/backend/
PROJECT_ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))  # credit-scoring-mlops/

os.chdir(HERE)
sys.path.insert(0, HERE)

os.environ.setdefault("MODEL_PATH", os.path.join(PROJECT_ROOT, "model", "credit_model.onnx"))
os.environ.setdefault("MODEL_DIR", os.path.join(PROJECT_ROOT, "model"))

import uvicorn  # noqa: E402
from app.main import app  # noqa: E402

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000)
