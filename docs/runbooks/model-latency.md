# Model Inference Latency

## Alert
- **Name**: HighModelInferenceLatency
- **Severity**: warning
- **Condition**: `histogram_quantile(0.99, rate(model_inference_latency_seconds_bucket[5m])) > 0.1` for 5m

## Symptom
ONNX model inference p99 exceeds 100ms.

## Diagnostics

```bash
# 1. Check model inference latency in Grafana
#    Panel: "Model Inference p99"

# 2. Check which model is deployed (FP32 vs INT8)
kubectl -n default get deployment credit-backend -o jsonpath='{.spec.template.spec.containers[0].image}'

# 3. Check CPU usage (ONNX is CPU-bound)
kubectl -n default top pods -l app=credit-backend

# 4. Check if model file is correct
kubectl -n default exec -it <pod-name> -- ls -la /app/model/
```

## Common Causes

| Cause | Fix |
|---|---|
| FP32 model instead of INT8 | Deploy INT8 image (1.34x faster) |
| CPU throttling | Increase CPU limit |
| Model file corrupted | Rebuild image, redeploy |
| High request rate (queueing) | Scale out with HPA |

## Resolution

1. **If FP32 model**: Redeploy with INT8 image
2. **If CPU-throttled**: `kubectl -n default set resources deployment/credit-backend -c backend --limits=cpu=2`
3. **If high load**: HPA should auto-scale, check: `kubectl -n default get hpa credit-backend-hpa`

## Prevention
- Use INT8 quantized model (1.34x faster, 65.7% smaller)
- CPU limit: 1 core per pod
- HPA: scale to 10 pods under load
