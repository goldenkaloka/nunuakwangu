import random
import re
from datetime import timedelta

from django.contrib import messages
from django.core.paginator import Paginator
from django.db.models import Count, F, Max, Prefetch, Q
from django.http import HttpResponsePermanentRedirect, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.template.loader import render_to_string
from django.urls import reverse
from django.utils import timezone
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST

from apps.orders.cart import Cart
from apps.products.models import Category, Product
from apps.stores.models import Store

from .models import Comment, Follow, Like, Post, PostProduct, Save

FEED_PAGE_SIZE = 10


def _post_queryset():
    """Posts that may be shown publicly, with everything the cards need."""
    return (
        Post.objects.filter(is_published=True, store__is_active=True)
        .select_related('store')
        .prefetch_related(
            'media',
            Prefetch(
                'post_products',
                queryset=PostProduct.objects.select_related('product'),
            ),
        )
        .order_by('-created_at', '-pk')
    )


def _categories():
    return (
        Category.objects.filter(store__is_active=True, products__is_active=True)
        .values('name')
        .annotate(total=Count('products'))
        .order_by('-total', 'name')[:14]
    )


def _active_stores():
    return (
        Store.objects.filter(is_active=True)
        .annotate(post_total=Count('posts', filter=Q(posts__is_published=True), distinct=True))
        .filter(post_total__gt=0)
        .order_by('-is_verified', '-post_total')[:8]
    )


def _latest_feed_ts():
    latest = (
        Post.objects.filter(is_published=True, store__is_active=True)
        .aggregate(latest=Max('created_at'))['latest']
    )
    return int(latest.timestamp() * 1000) if latest else 0


def _feed_seed(request):
    raw = (request.GET.get('seed') or '').strip()
    return int(raw) if raw.isdigit() else random.randint(1, 2147483647)


def _feed_before(request):
    """Snapshot the newest pk so new posts never shift an ongoing shuffle."""
    raw = (request.GET.get('before') or '').strip()
    if raw.isdigit():
        return int(raw)
    return (
        Post.objects.filter(is_published=True, store__is_active=True)
        .aggregate(latest=Max('pk'))['latest'] or 0
    )


def _shuffled_post_ids(seed, before):
    queryset = _post_queryset().filter(pk__lte=before)
    ids = list(queryset.values_list('pk', flat=True))
    random.Random(seed).shuffle(ids)
    return ids


def _posts_in_order(ids):
    if not ids:
        return []
    posts = _post_queryset().filter(pk__in=ids)
    by_id = {post.pk: post for post in posts}
    return [by_id[pk] for pk in ids if pk in by_id]


def home_view(request):
    seed = _feed_seed(request)
    before = _feed_before(request)
    ids = _shuffled_post_ids(seed, before)

    paginator = Paginator(ids, FEED_PAGE_SIZE)
    page = paginator.get_page(request.GET.get('page'))
    page.object_list = _posts_in_order(page.object_list)

    request.seo = {
        'title': 'Nunua Kwangu — Bidhaa mpya kutoka maduka ya Tanzania',
        'description': (
            'Gundua bidhaa mpya kutoka maduka madogo Tanzania. Kila post ni bidhaa, '
            'kila bidhaa ina link ya kununua kwa malipo salama.'
        ),
        'og_type': 'website',
    }

    return render(request, 'feed/home.html', {
        'page': page,
        'seed': seed,
        'before': before,
        'next_page': page.next_page_number() if page.has_next() else 0,
        'has_next': page.has_next(),
        'latest_ts': _latest_feed_ts(),
        'categories': _categories(),
        'active_stores': _active_stores(),
        'feed_title': 'Nyumbani',
    })


def load_more_view(request):
    """Return the next random page of feed cards as JSON for infinite scroll."""
    seed = _feed_seed(request)
    before = _feed_before(request)
    ids = _shuffled_post_ids(seed, before)

    paginator = Paginator(ids, FEED_PAGE_SIZE)
    page = paginator.get_page(request.GET.get('page'))
    html = render_to_string(
        'feed/partials/post_cards.html',
        {'posts': _posts_in_order(page.object_list)},
        request=request,
    )
    return JsonResponse({
        'html': html,
        'has_next': page.has_next(),
        'next_page': page.next_page_number() if page.has_next() else 0,
    })


def latest_post_view(request):
    """Lightweight poll used to show the 'Bidhaa mpya' pill."""
    return JsonResponse({'latest_ts': _latest_feed_ts()})


def explore_view(request):
    """One discovery page: browse by category/region or search everything."""
    posts = _post_queryset()
    query = (request.GET.get('q') or '').strip()
    category = (request.GET.get('category') or '').strip()
    region = (request.GET.get('region') or '').strip()
    stores = Store.objects.none()
    products = Product.objects.none()

    if query:
        stores = (
            Store.objects.filter(is_active=True)
            .filter(Q(name__icontains=query) | Q(location__icontains=query) | Q(bio__icontains=query))
            .order_by('-is_verified', 'name')[:12]
        )
        products = (
            Product.objects.filter(is_active=True, store__is_active=True)
            .filter(Q(name__icontains=query) | Q(description__icontains=query))
            .select_related('store')
            .order_by('-created_at')[:24]
        )
        posts = posts.filter(
            Q(caption__icontains=query)
            | Q(store__name__icontains=query)
            | Q(post_products__product__name__icontains=query)
        )

    if category:
        posts = posts.filter(post_products__product__category__name__iexact=category)
    if region:
        posts = posts.filter(store__location__icontains=region)

    posts = posts.distinct()
    paginator = Paginator(posts, 24)
    page = paginator.get_page(request.GET.get('page'))

    request.seo = {
        'title': f'Tafuta {query} - Nunua Kwangu' if query else 'Gundua bidhaa - Nunua Kwangu',
        'description': (
            f'Matokeo ya {query} kwenye Nunua Kwangu.'
            if query
            else 'Chunguza bidhaa kutoka maduka ya Tanzania kwa kategoria na mkoa.'
        ),
        'og_type': 'website',
        'robots': 'noindex, follow' if query else 'index, follow',
    }

    return render(request, 'feed/explore.html', {
        'page': page,
        'posts': page.object_list,
        'stores': stores,
        'products': products,
        'categories': _categories(),
        'query': query,
        'category': category,
        'region': region,
        'feed_title': 'Gundua',
    })


def post_detail_view(request, pk):
    post = get_object_or_404(_post_queryset(), pk=pk)

    Post.objects.filter(pk=post.pk).update(views_count=F('views_count') + 1)
    post.views_count += 1

    product = post.primary_product
    store = post.store
    cart = Cart(request, store.id)
    categories = store.categories.all()
    related_products = store.products.filter(is_active=True)
    if product:
        related_products = related_products.exclude(pk=product.pk)
    related_products = related_products[:4]

    title = product.name if product else store.name
    description = post.caption or (product.description if product else '') or store.name

    request.seo = {
        'title': f'{title} — {store.name}',
        'description': description[:155],
        'og_type': 'product' if product else 'article',
    }
    media = post.primary_media
    if media and media.image:
        request.seo['image'] = request.build_absolute_uri(media.image.url)
    elif product and product.main_image:
        request.seo['image'] = request.build_absolute_uri(product.main_image.url)

    if product:
        # The product page is the canonical shopping page; keep the shared
        # post link working without competing with it in search.
        request.seo['canonical'] = request.build_absolute_uri(product.get_absolute_url())
        request.seo['robots'] = 'noindex, follow'

    return render(request, 'feed/post_detail.html', {
        'post': post,
        'product': product,
        'store': store,
        'cart': cart,
        'categories': categories,
        'related_products': related_products,
        'feed_title': store.name,
    })


def store_profile_view(request, slug):
    """One canonical store page: send feed visitors to the storefront."""
    store = get_object_or_404(Store.objects.filter(is_active=True), slug=slug)
    target = reverse('storefront:store_home', args=[store.slug])
    query = request.GET.urlencode()
    if query:
        target = f'{target}?{query}'
    return HttpResponsePermanentRedirect(target)


def search_view(request):
    """Search and explore are one page now; keep old links working."""
    target = reverse('feed:explore')
    query = request.GET.urlencode()
    if query:
        target = f'{target}?{query}'
    return HttpResponsePermanentRedirect(target)


def _json_login_required(request):
    if request.user.is_authenticated:
        return None
    return JsonResponse(
        {'ok': False, 'error': 'login_required', 'login_url': '/accounts/login/'},
        status=401,
    )


@require_POST
def like_toggle_view(request, pk):
    denied = _json_login_required(request)
    if denied:
        return denied

    post = get_object_or_404(Post.objects.filter(is_published=True), pk=pk)
    like, created = Like.objects.get_or_create(post=post, user=request.user)
    if not created:
        like.delete()

    return JsonResponse({
        'ok': True,
        'active': created,
        'count': post.likes.count(),
    })


@require_POST
def save_toggle_view(request, pk):
    denied = _json_login_required(request)
    if denied:
        return denied

    post = get_object_or_404(Post.objects.filter(is_published=True), pk=pk)
    saved, created = Save.objects.get_or_create(post=post, user=request.user)
    if not created:
        saved.delete()

    return JsonResponse({
        'ok': True,
        'active': created,
        'count': post.saves.count(),
    })


SPAM_PATTERN = re.compile(r'(https?://|www\.|(?:\+?255|0)[67]\d{8})', re.IGNORECASE)


@require_POST
def comment_create_view(request, pk):
    post = get_object_or_404(Post.objects.filter(is_published=True), pk=pk)
    next_url = request.POST.get('next') or post.get_absolute_url()
    if not url_has_allowed_host_and_scheme(next_url, allowed_hosts={request.get_host()}):
        next_url = post.get_absolute_url()

    if not request.user.is_authenticated:
        return redirect(f'/accounts/login/?next={next_url}')

    body = (request.POST.get('body') or '').strip()
    if not body:
        messages.error(request, 'Andika maoni kwanza.')
        return redirect(next_url)
    if len(body) > 500:
        messages.error(request, 'Maoni hayawezi kuzidi herufi 500.')
        return redirect(next_url)
    if SPAM_PATTERN.search(body):
        messages.error(request, 'Maoni yenye link au namba ya simu hayaruhusiwi. Wasiliana na duka kupitia kitufe cha WhatsApp.')
        return redirect(next_url)

    recent = Comment.objects.filter(
        user=request.user,
        created_at__gte=timezone.now() - timedelta(minutes=1),
    ).count()
    if recent >= 6:
        messages.error(request, 'Umeandika maoni mengi kwa muda mfupi. Subiri dakika moja.')
        return redirect(next_url)

    Comment.objects.create(post=post, user=request.user, body=body)
    messages.success(request, 'Maoni yako yamechapishwa.')
    return redirect(next_url)


@require_POST
def follow_toggle_view(request, slug):
    denied = _json_login_required(request)
    if denied:
        return denied

    store = get_object_or_404(Store.objects.filter(is_active=True), slug=slug)
    if store.owner_id == request.user.id:
        return JsonResponse(
            {'ok': False, 'error': 'cannot_follow_own_store'},
            status=400,
        )

    follow, created = Follow.objects.get_or_create(follower=request.user, store=store)
    if not created:
        follow.delete()

    return JsonResponse({
        'ok': True,
        'following': created,
        'count': store.followers.count(),
    })
