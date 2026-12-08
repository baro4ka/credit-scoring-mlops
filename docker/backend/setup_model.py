"""Setup: copy model files for local testing."""
import os
import shutil

base = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
model_src = os.path.join(base, "model")
model_dst = os.path.join(os.path.dirname(__file__), "model")

os.makedirs(model_dst, exist_ok=True)

for f in ["credit_model.onnx", "credit_model_int8.onnx"]:
    src = os.path.join(model_src, f)
    dst = os.path.join(model_dst, f)
    if os.path.exists(src):
        shutil.copy2(src, dst)
        print(f"Copied {f} -> {dst} ({os.path.getsize(dst)} bytes)")

# main.py expects model/model.onnx
onnx_dst = os.path.join(model_dst, "model.onnx")
if os.path.exists(os.path.join(model_dst, "credit_model.onnx")):
    shutil.copy2(os.path.join(model_dst, "credit_model.onnx"), onnx_dst)
    print(f"Copied credit_model.onnx -> model.onnx")

print("Model files ready for local testing")
