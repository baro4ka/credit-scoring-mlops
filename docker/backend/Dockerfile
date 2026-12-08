# Stage 1: Build ONNX model from PyTorch checkpoint (NN на UCI)
# model/ (credit_model.pt, feature_spec.json, scaler_*.npy) + scripts/ + data/ берутся
# из корня репозитория (build context = корень). DVC доступен в builder-стадии.
FROM python:3.11-slim AS builder
WORKDIR /app
COPY docker/backend/requirements-build.txt ./requirements-build.txt
RUN pip install --no-cache-dir -r requirements-build.txt
# Модель + данные для конвертации (ONNX) и валидации
COPY model/ ./model/
COPY scripts/ ./scripts/
COPY data/ ./data/
RUN python scripts/model_training/onnx_conversion.py

# Stage 2: Runtime (без torch — только ONNX Runtime + feature engineering)
FROM python:3.11-slim
WORKDIR /app
COPY docker/backend/requirements.txt ./requirements.txt
RUN pip install --no-cache-dir -r requirements.txt
COPY docker/backend/app/ ./app/
# Модельные артефакты: ONNX + scaler + feature_spec (нужны для feature_prep)
COPY --from=builder /app/model/credit_model.onnx ./model/credit_model.onnx
COPY --from=builder /app/model/credit_model.onnx.data ./model/credit_model.onnx.data
COPY --from=builder /app/model/feature_spec.json ./model/feature_spec.json
COPY --from=builder /app/model/scaler_mean.npy ./model/scaler_mean.npy
COPY --from=builder /app/model/scaler_scale.npy ./model/scaler_scale.npy
EXPOSE 8000
ENV MODEL_PATH=/app/model/credit_model.onnx
ENV MODEL_DIR=/app/model
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
