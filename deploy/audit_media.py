import mimetypes

import boto3
from botocore.config import Config
from django.conf import settings

from apps.products.models import Product, ProductImage
from apps.stores.models import Banner, Store

TARGETS = ((Store, 'logo'), (Banner, 'image'), (Product, 'main_image'), (ProductImage, 'image'))
bad = []
total = 0
for model, field_name in TARGETS:
    for obj in model.objects.all().iterator():
        field = getattr(obj, field_name)
        if not field or not field.name:
            continue
        total += 1
        if not field.name.lower().endswith('.webp'):
            bad.append((model.__name__, obj.pk, field.name))

print('DB image fields:', total, 'non-webp:', len(bad))
for row in bad:
    print('NON_WEBP', row)

client = boto3.client(
    's3',
    endpoint_url=settings.AWS_S3_ENDPOINT_URL,
    region_name=settings.AWS_S3_REGION_NAME,
    aws_access_key_id=settings.AWS_ACCESS_KEY_ID,
    aws_secret_access_key=settings.AWS_SECRET_ACCESS_KEY,
    config=Config(signature_version='s3v4', s3={'addressing_style': 'path'}),
)
counts = {}
sizes = {}
paginator = client.get_paginator('list_objects_v2')
for page in paginator.paginate(Bucket=settings.AWS_STORAGE_BUCKET_NAME):
    for entry in page.get('Contents', []):
        ext = entry['Key'].rsplit('.', 1)[-1].lower()
        counts[ext] = counts.get(ext, 0) + 1
        sizes[ext] = sizes.get(ext, 0) + entry['Size']
print('BUCKET_OBJECTS', counts)
print('BUCKET_BYTES', sizes)
