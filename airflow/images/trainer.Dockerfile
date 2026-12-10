# credit-trainer: переобучение NN на новых данных (Airflow task retrain_model, GPU)
# Build: docker build -f airflow/images/trainer.Dockerfile -t cr.yandex/crpk4u2d1dcukcnbk0jv/credit-trainer:latest .
FROM python:3.11-slim
WORKDIR /app
RUN pip install --no-cache-dir \
    torch --index-url https://download.pytorch.org/whl/cu121 \
    onnx \
    onnxruntime \
    numpy \
    pandas \
    scikit-learn
COPY scripts/ ./scripts/
COPY data/ ./data/
# Вход: DATA_PATH (новые данные, csv/parquet), OUTPUT_MODEL (candidate.pt)
CMD ["sh", "-c", "python scripts/model_training/train.py --data-path ${DATA_PATH:-data/UCI_Credit_Card.csv}"]
