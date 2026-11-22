"""
Storage backend for media files stored in RustFS (S3-compatible).

RustFS is reached over the internal Docker network for reads/writes, while
browsers fetch the same objects through nginx at MEDIA_URL.  That keeps the
S3 port private and lets nginx cache images aggressively.
"""

import mimetypes
from urllib.parse import quote

from django.conf import settings
from storages.backends.s3 import S3Storage

# Python's mimetypes database does not include WebP on slim images.
mimetypes.add_type('image/webp', '.webp')
mimetypes.add_type('image/jpeg', '.jpg')
mimetypes.add_type('image/jpeg', '.jpeg')
mimetypes.add_type('image/png', '.png')


class PublicMediaStorage(S3Storage):
    """S3 storage whose public URLs point at the nginx /media/ proxy."""

    def _get_write_parameters(self, name, content=None):
        params = super()._get_write_parameters(name, content)
        content_type = mimetypes.guess_type(name)[0]
        if content_type:
            params['ContentType'] = content_type
        return params

    def url(self, name, parameters=None, expire=None, http_method=None):
        if not name:
            return ''
        media_url = settings.MEDIA_URL.rstrip('/')
        key = quote(str(name).lstrip('/'), safe='/')
        return f'{media_url}/{key}'
