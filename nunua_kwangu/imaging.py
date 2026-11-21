"""
Msaidizi wa picha: hubadilisha picha zilizopakiwa kuwa WebP zilizobanwa.

WebP ni nyepesi kwa 25–35% kuliko JPEG kwa ubora sawa, kwa hiyo kurasa
zinapakia haraka kwenye simu na data ndogo.

Mipangilio inaweza kubadilishwa kupitia .env:
    IMAGE_MAX_SIDE=1600
    IMAGE_WEBP_QUALITY=82
    IMAGE_WEBP_METHOD=6

Matumizi (kwenye model save):
    if self.main_image and not self.main_image._committed:
        optimized = to_webp(self.main_image)
        if optimized:
            self.main_image = optimized
"""

from io import BytesIO
from pathlib import Path

from django.conf import settings
from django.core.files.base import ContentFile
from PIL import Image, ImageOps

# Ukubwa wa juu kabisa kwa upande mmoja (px). Picha kubwa hupunguzwa.
MAX_SIDE = 1600

# Ubora wa WebP (0–100). 82 ni uwiano mzuri wa ubora na ukubwa.
WEBP_QUALITY = 82

# 6 = compression effort ya juu zaidi (polepole kidogo, faili ndogo).
WEBP_METHOD = 6

# Zuia "decompression bombs" (picha kubwa kupita kiasi).
try:
    Image.MAX_IMAGE_PIXELS = 50_000_000
except Exception:
    pass


def _setting(name, default):
    return getattr(settings, name, default)


def to_webp(field_file, max_side=None, quality=None):
    """
    Badilisha FieldFile kuwa ContentFile ya WebP iliyobanwa na kupunguzwa ukubwa.

    Hurudisha None kama picha haiwezi kusomwa (faili si picha, n.k.).
    Inafanya kazi kwa faili za local na za S3/RustFS (hazihitaji seek).
    """
    if not field_file or not getattr(field_file, 'name', ''):
        return None

    max_side = max_side or _setting('IMAGE_MAX_SIDE', MAX_SIDE)
    quality = quality or _setting('IMAGE_WEBP_QUALITY', WEBP_QUALITY)
    method = _setting('IMAGE_WEBP_METHOD', WEBP_METHOD)

    try:
        field_file.seek(0)
    except Exception:
        pass

    try:
        data = field_file.read()
    except Exception:
        return None

    if not data:
        return None

    try:
        image = Image.open(BytesIO(data))
        image.load()
    except Exception:
        return None

    # Picha za simu zinaweza kuwa zimepinduliwa (EXIF)
    try:
        image = ImageOps.exif_transpose(image)
    except Exception:
        pass

    # WebP haihitaji alpha kwa picha za bidhaa — weka background nyeupe
    if image.mode in ('RGBA', 'LA', 'P'):
        rgba = image.convert('RGBA')
        background = Image.new('RGB', rgba.size, (255, 255, 255))
        background.paste(rgba, mask=rgba.split()[-1])
        image = background
    elif image.mode != 'RGB':
        image = image.convert('RGB')

    # Punguza ukubwa kama ni mkubwa kuliko kikomo
    if max(image.size) > max_side:
        try:
            resample = Image.Resampling.LANCZOS
        except AttributeError:
            resample = Image.LANCZOS
        image.thumbnail((max_side, max_side), resample)

    buffer = BytesIO()
    try:
        image.save(
            buffer,
            format='WEBP',
            quality=quality,
            method=method,
            optimize=True,
        )
    except Exception:
        # Older Pillow builds may not accept method/optimize together.
        buffer = BytesIO()
        image.save(buffer, format='WEBP', quality=quality)

    stem = Path(field_file.name).stem or 'picha'
    content = ContentFile(buffer.getvalue(), name=f'{stem}.webp')
    content.content_type = 'image/webp'
    return content
