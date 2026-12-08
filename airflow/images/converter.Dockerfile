# credit-converter: конвертация candidate.pt → ONNX (Airflow task convert_onnx)
# Build: docker build -f airflow/images/converter.Dockerfile -t cr.yandex/crpk4u2d1dcukcnbk0jv/credit-converter:latest .
FROM python:3.11-slim
WORKDIR /app
RUN pip install --no-cache-dir \
    torch --index-url https://download.pytorch.org/whl/cpu \
    onnx \
    onnxruntime \
    numpy \
    pandas \
    scikit-learn
COPY scripts/ ./scripts/
COPY data/ ./data/
# Вход: INPUT_MODEL (candidate.pt), OUTPUT_ONNX (candidate.onnx)
CMD ["sh", "-c", "python scripts/model_training/onnx_conversion.py"]
