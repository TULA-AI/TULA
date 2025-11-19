import boto3
from botocore.client import Config
import os

# Minio configuration (ensure these are loaded from environment variables in a real app)
MINIO_ENDPOINT = os.getenv("MINIO_ENDPOINT", "http://localhost:9000")
MINIO_ACCESS_KEY = os.getenv("MINIO_ACCESS_KEY", "minioadmin")
MINIO_SECRET_KEY = os.getenv("MINIO_SECRET_KEY", "minioadmin")
MINIO_BUCKET_NAME = os.getenv("MINIO_BUCKET_NAME", "a-bucket")

# Initialize S3 client (compatible with Minio)
s3 = boto3.client(
    's3',
    endpoint_url=MINIO_ENDPOINT,
    aws_access_key_id=MINIO_ACCESS_KEY,
    aws_secret_access_key=MINIO_SECRET_KEY,
    config=Config(signature_version='s3v4')
)

def upload_file_to_minio(file_content: bytes, object_name: str, content_type: str = "application/octet-stream"):
    """
    Uploads a file to the configured Minio bucket.
    """
    try:
        s3.put_object(
            Bucket=MINIO_BUCKET_NAME,
            Key=object_name,
            Body=file_content,
            ContentType=content_type
        )
        print(f"Successfully uploaded {object_name} to Minio.")
        return True
    except Exception as e:
        print(f"Error uploading {object_name} to Minio: {e}")
        return False

def create_bucket_if_not_exists(bucket_name: str):
    """
    Creates a bucket if it does not already exist.
    """
    try:
        s3.head_bucket(Bucket=bucket_name)
    except:
        s3.create_bucket(Bucket=bucket_name)
        print(f"Bucket '{bucket_name}' created.")

# Ensure the bucket exists when the client is initialized
create_bucket_if_not_exists(MINIO_BUCKET_NAME)