import json

import boto3
from botocore.config import Config
from botocore.exceptions import ClientError
from django.conf import settings
from django.core.management.base import BaseCommand, CommandError


class Command(BaseCommand):
    help = 'Create the RustFS bucket and make product images publicly readable.'

    def handle(self, *args, **options):
        if not settings.USE_S3_MEDIA:
            self.stdout.write('USE_S3_MEDIA is False; skipping RustFS setup.')
            return

        bucket = settings.AWS_STORAGE_BUCKET_NAME
        client = boto3.client(
            's3',
            endpoint_url=settings.AWS_S3_ENDPOINT_URL,
            region_name=settings.AWS_S3_REGION_NAME,
            aws_access_key_id=settings.AWS_ACCESS_KEY_ID,
            aws_secret_access_key=settings.AWS_SECRET_ACCESS_KEY,
            config=Config(
                signature_version='s3v4',
                s3={'addressing_style': 'path'},
                retries={'max_attempts': 8, 'mode': 'standard'},
            ),
        )

        created = False
        try:
            client.head_bucket(Bucket=bucket)
        except ClientError as exc:
            status = exc.response.get('ResponseMetadata', {}).get('HTTPStatusCode')
            code = str(exc.response.get('Error', {}).get('Code', ''))
            if status == 404 or code in ('404', 'NoSuchBucket', 'NotFound'):
                client.create_bucket(Bucket=bucket)
                created = True
            else:
                raise CommandError(f'Cannot access bucket {bucket!r}: {exc}') from exc

        policy = {
            'Version': '2012-10-17',
            'Statement': [
                {
                    'Sid': 'PublicReadProductImages',
                    'Effect': 'Allow',
                    'Principal': '*',
                    'Action': ['s3:GetObject'],
                    'Resource': [f'arn:aws:s3:::{bucket}/*'],
                }
            ],
        }
        client.put_bucket_policy(Bucket=bucket, Policy=json.dumps(policy))

        # Browsers only need GET/HEAD for <img> tags, but CORS keeps the
        # console and any future JS image tooling working.
        try:
            client.put_bucket_cors(
                Bucket=bucket,
                CORSConfiguration={
                    'CORSRules': [
                        {
                            'AllowedMethods': ['GET', 'HEAD'],
                            'AllowedOrigins': ['*'],
                            'AllowedHeaders': ['*'],
                            'MaxAgeSeconds': 86400,
                        }
                    ]
                },
            )
        except Exception as exc:  # CORS is not critical for image rendering.
            self.stderr.write(f'Bucket CORS not set: {exc}')

        action = 'created' if created else 'already exists'
        self.stdout.write(
            self.style.SUCCESS(
                f'RustFS bucket {bucket!r} {action}; public read policy applied.'
            )
        )
