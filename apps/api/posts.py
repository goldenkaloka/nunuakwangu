"""Seller API for the Instagram-style Studio posts.

The seller app captures or imports a photo, applies a light edit, tags a
product and publishes. Each published post appears on the public feed and
links to the existing single-store checkout.
"""

from django.urls import reverse
from django.utils import timezone
from django.views.decorators.csrf import csrf_exempt

from apps.feed.models import Post, PostMedia, PostProduct
from apps.products.models import Product

from .auth import body, fail, ok, seller_required
from .views import MAX_UPLOAD_BYTES, _product, _upload_ok

MAX_POST_MEDIA = 6


def _post_image(post, request):
    media = post.primary_media
    if media and media.image:
        return request.build_absolute_uri(media.image.url)
    product = post.primary_product
    if product and product.main_image:
        return request.build_absolute_uri(product.main_image.url)
    return None


def _post_payload(post, request):
    product = post.primary_product
    return {
        'id': post.pk,
        'caption': post.caption,
        'url': request.build_absolute_uri(post.get_absolute_url()),
        'image': _post_image(post, request),
        'is_published': post.is_published,
        'created_at': post.created_at.isoformat(),
        'likes': post.likes.count(),
        'comments': post.comments.count(),
        'product': _product(product, request) if product else None,
    }


def _store_posts(store):
    return (
        Post.objects.filter(store=store)
        .select_related('store')
        .prefetch_related(
            'media',
            'post_products__product',
        )
        .order_by('-created_at', '-pk')
    )


@csrf_exempt
@seller_required
def posts_view(request):
    if request.method == 'GET':
        posts = _store_posts(request.store)[:60]
        return ok({'posts': [_post_payload(post, request) for post in posts]})

    if request.method != 'POST':
        return fail('Method not allowed.', 405)

    # Accept both multipart (with a photo) and JSON (caption/product only).
    if request.content_type and request.content_type.startswith('multipart/'):
        caption = (request.POST.get('caption') or '').strip()
        product_id = request.POST.get('product_id')
        uploads = request.FILES.getlist('images') or request.FILES.getlist('image')
    else:
        data = body(request)
        if data is None:
            return fail('Ombi si sahihi.')
        caption = (data.get('caption') or '').strip()
        product_id = data.get('product_id')
        uploads = []

    if len(caption) > 2200:
        return fail('Maelezo ni marefu mno. Tumia herufi 2,200 au chini.')

    product = None
    if product_id not in (None, ''):
        try:
            product = request.store.products.filter(pk=int(product_id)).first()
        except (TypeError, ValueError):
            product = None
        if product is None:
            return fail('Bidhaa uliyochagua haipatikani kwenye duka lako.')

    if not uploads and product is None:
        return fail('Chagua picha au bidhaa kabla ya kuchapisha.')

    for upload in uploads:
        if not _upload_ok(upload):
            return fail('Picha ni kubwa mno. Tumia picha chini ya 8MB.')
    if len(uploads) > MAX_POST_MEDIA:
        return fail(f'Post moja inaweza kuwa na picha hadi {MAX_POST_MEDIA}.')

    post = Post.objects.create(store=request.store, caption=caption)
    for index, upload in enumerate(uploads):
        PostMedia.objects.create(post=post, image=upload, order=index)
    if product is not None:
        PostProduct.objects.create(post=post, product=product)

    post = _store_posts(request.store).get(pk=post.pk)
    return ok({'post': _post_payload(post, request)}, status=201)


@csrf_exempt
@seller_required
def post_detail_view(request, pk):
    post = _store_posts(request.store).filter(pk=pk).first()
    if post is None:
        return fail('Post haipatikani.', 404)

    if request.method == 'GET':
        return ok({'post': _post_payload(post, request)})

    if request.method == 'POST':
        if request.content_type and request.content_type.startswith('multipart/'):
            caption = request.POST.get('caption')
            is_published = request.POST.get('is_published')
            uploads = request.FILES.getlist('images') or request.FILES.getlist('image')
        else:
            data = body(request)
            if data is None:
                return fail('Ombi si sahihi.')
            caption = data.get('caption')
            is_published = data.get('is_published')
            uploads = []

        if caption is not None:
            caption = str(caption).strip()
            if len(caption) > 2200:
                return fail('Maelezo ni marefu mno. Tumia herufi 2,200 au chini.')
            post.caption = caption
        if is_published is not None:
            post.is_published = bool(is_published)
        post.save()

        for upload in uploads:
            if not _upload_ok(upload):
                return fail('Picha ni kubwa mno. Tumia picha chini ya 8MB.')
            if post.media.count() >= MAX_POST_MEDIA:
                return fail(f'Post moja inaweza kuwa na picha hadi {MAX_POST_MEDIA}.')
            PostMedia.objects.create(
                post=post,
                image=upload,
                order=post.media.count(),
            )

        post = _store_posts(request.store).get(pk=post.pk)
        return ok({'post': _post_payload(post, request)})

    return fail('Method not allowed.', 405)


@csrf_exempt
@seller_required
def post_delete_view(request, pk):
    post = _store_posts(request.store).filter(pk=pk).first()
    if post is None:
        return fail('Post haipatikani.', 404)
    if request.method != 'POST':
        return fail('Method not allowed.', 405)
    post.delete()
    return ok({'deleted': True})


@csrf_exempt
@seller_required
def post_share_link_view(request, pk):
    """Return the canonical share message for a published post.

    The app uses the product short link so shared captions keep working even
    if the post is edited later.
    """
    post = _store_posts(request.store).filter(pk=pk).first()
    if post is None:
        return fail('Post haipatikani.', 404)

    product = post.primary_product
    if product is None:
        return fail('Post hii haina bidhaa.', 400)

    short_url = request.build_absolute_uri(
        reverse('product_short_link', args=[product.share_code])
    )
    return ok({
        'url': request.build_absolute_uri(product.get_absolute_url()),
        'short_url': short_url,
        'message': f'{product.name}\n{short_url}',
        'product': _product(product, request),
        'generated_at': timezone.now().isoformat(),
    })
