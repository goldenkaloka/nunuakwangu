import mimetypes

import boto3
from botocore.config import Config
from django.conf import settings
from django.core.management.base import BaseCommand

mimetypes.add_type('image/webp', '.webp')
mimetypes.add_type('image/jpeg', '.jpg')
mimetypes.add_type('image/jpeg', '.jpeg')
mimetypes.add_type('image/png', '.png')


class Command(BaseCommand):
    help = 'Repair Content-Type/Cache-Control metadata on existing RustFS media objects.'

    def handle(self, *args, **options):
        if not settings.USE_S3_MEDIA:
            self.stdout.write('USE_S3_MEDIA is False; nothing to repair.')
            return

        bucket = settings.AWS_STORAGE_BUCKET_NAME
        client = boto3.client(
            's3',
            endpoint_url=settings.AWS_S3_ENDPOINT_URL,
            region_name=settings.AWS_S3_REGION_NAME,
            aws_access_key_id=settings.AWS_ACCESS_KEY_ID,
            aws_secret_access_key=settings.AWS_SECRET_ACCESS_KEY,
            config=Config(signature_version='s3v4', s3={'addressing_style': 'path'}),
        )

        fixed = 0
        paginator = client.get_paginator('list_objects_v2')
        for page in paginator.paginate(Bucket=bucket):
            for entry in page.get('Contents', []):
                key = entry['Key']
                content_type = mimetypes.guess_type(key)[0] or 'application/octet-stream'
                body = client.get_object(Bucket=bucket, Key=key)['Body'].read()
                client.put_object(
                    Bucket=bucket,
                    Key=key,
                    Body=body,
                    ContentType=content_type,
                    CacheControl='public, max-age=31536000, immutable',
                )
                fixed += 1
                self.stdout.write(f'{key} -> {content_type}')

        self.stdout.write(self.style.SUCCESS(f'Repaired metadata on {fixed} object(s).'))
