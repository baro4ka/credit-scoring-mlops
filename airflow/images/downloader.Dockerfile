# credit-data-downloader: загрузка новой порции данных из S3 (Airflow task download_data)
# Build: docker build -f airflow/images/downloader.Dockerfile -t cr.yandex/crpk4u2d1dcukcnbk0jv/credit-data-downloader:latest .
FROM python:3.11-slim
WORKDIR /app
RUN pip install --no-cache-dir \
    boto3 \
    pandas \
    pyarrow
# Вход: S3_ENDPOINT, BUCKET, OUTPUT_PATH
# Загружает production/latest.parquet из Object Storage в OUTPUT_PATH
CMD ["sh", "-c", "python -c \"import boto3, os; from io import BytesIO; import pandas as pd; s3=boto3.client('s3', endpoint_url=os.environ['S3_ENDPOINT'], aws_access_key_id=os.environ.get('S3_ACCESS_KEY'), aws_secret_access_key=os.environ.get('S3_SECRET_KEY')); o=s3.get_object(Bucket=os.environ['BUCKET'], Key='production/latest.parquet'); df=pd.read_parquet(BytesIO(o['Body'].read())); df.to_parquet(os.environ['OUTPUT_PATH']); print('rows:', len(df))\""]
