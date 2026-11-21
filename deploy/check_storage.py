import boto3
from botocore.config import Config
from django.conf import settings

client = boto3.client(
    's3',
    endpoint_url=settings.AWS_S3_ENDPOINT_URL,
    region_name=settings.AWS_S3_REGION_NAME,
    aws_access_key_id=settings.AWS_ACCESS_KEY_ID,
    aws_secret_access_key=settings.AWS_SECRET_ACCESS_KEY,
    config=Config(signature_version='s3v4', s3={'addressing_style': 'path'}),
)
key = 'stores/banners/ofa_ya_wiki_-_30_off.webp'
result = client.head_object(Bucket=settings.AWS_STORAGE_BUCKET_NAME, Key=key)
for field in ('ContentType', 'CacheControl', 'ContentLength', 'Metadata'):
    print(field, '=', result.get(field))
