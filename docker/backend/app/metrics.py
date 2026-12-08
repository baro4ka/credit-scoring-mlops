from prometheus_fastapi_instrumentator import Instrumentator
from prometheus_client import Histogram, Counter, Gauge

MODEL_INFERENCE_LATENCY = Histogram(
    "model_inference_latency_seconds",
    "Model inference latency",
    buckets=(0.005, 0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1.0, 2.5),
)
PREDICTION_DISTRIBUTION = Counter(
    "model_predictions_total",
    "Prediction count by class",
    ["predicted_class"],
)
GPU_MEMORY_USAGE = Gauge("gpu_memory_usage_bytes", "GPU memory usage in bytes")


def setup_metrics(app):
    Instrumentator().instrument(app).expose(app, endpoint="/metrics")
