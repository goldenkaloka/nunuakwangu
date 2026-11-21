import os
from pathlib import Path

from django.conf import settings
from django.core.files import File
from django.core.files.storage import default_storage
from django.core.management.base import BaseCommand


class Command(BaseCommand):
    help = 'Upload existing local media files into RustFS (S3 storage).'

    def handle(self, *args, **options):
        if not settings.USE_S3_MEDIA:
            self.stdout.write('USE_S3_MEDIA is False; nothing to upload.')
            return

        root = Path(settings.MEDIA_ROOT)
        if not root.exists():
            self.stdout.write(f'No local media directory at {root}.')
            return

        uploaded = 0
        skipped = 0
        for path in sorted(root.rglob('*')):
            if not path.is_file():
                continue
            relative = path.relative_to(root).as_posix()
            if default_storage.exists(relative):
                skipped += 1
                continue
            with path.open('rb') as handle:
                default_storage.save(relative, File(handle))
            uploaded += 1
            self.stdout.write(f'uploaded {relative}')

        self.stdout.write(
            self.style.SUCCESS(
                f'Media sync complete: {uploaded} uploaded, {skipped} already present.'
            )
        )
