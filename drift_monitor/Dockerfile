FROM python:3.11-slim
WORKDIR /app
RUN pip install --no-cache-dir \
    evidently==0.6.7 \
    scikit-learn \
    "pandas>=2.0,<3.0" \
    pyarrow \
    boto3 \
    requests
COPY drift_report.py trigger_retraining.py .
CMD ["sh", "-c", "python drift_report.py && python trigger_retraining.py"]
