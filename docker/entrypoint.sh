#!/bin/sh
set -e

python manage.py migrate --noinput
python manage.py collectstatic --noinput

if [ "${USE_S3_MEDIA:-False}" = "True" ]; then
  # RustFS may still be starting; wait for its S3 port before creating the bucket.
  python - <<'PY'
import os
import socket
import sys
import time
from urllib.parse import urlparse

endpoint = os.environ.get('RUSTFS_ENDPOINT', 'http://rustfs:9000')
parsed = urlparse(endpoint)
host = parsed.hostname or 'rustfs'
port = parsed.port or 9000

for _ in range(60):
    try:
        with socket.create_connection((host, port), timeout=2):
            break
    except OSError:
        time.sleep(2)
else:
    print(f'RustFS is not reachable at {endpoint}', file=sys.stderr)
    sys.exit(1)
PY

  python manage.py init_storage
fi

exec "$@"
