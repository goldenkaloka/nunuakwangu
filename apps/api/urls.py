from django.urls import path

from . import posts, views

app_name = 'seller_api'

urlpatterns = [
    path('v1/login/', views.login_view, name='login'),
    path('v1/logout/', views.logout_view, name='logout'),
    path('v1/overview/', views.overview_view, name='overview'),
    path('v1/store/', views.store_view, name='store'),
    path('v1/store/logo/', views.store_logo_view, name='store_logo'),
    path('v1/products/', views.products_view, name='products'),
    path('v1/products/<int:pk>/', views.product_detail_view, name='product_detail'),
    path('v1/products/<int:pk>/delete/', views.product_delete_view, name='product_delete'),
    path('v1/products/<int:pk>/image/', views.product_image_view, name='product_image'),
    path('v1/products/<int:pk>/gallery/', views.product_gallery_view, name='product_gallery'),
    path(
        'v1/products/<int:pk>/gallery/<int:image_id>/delete/',
        views.product_gallery_delete_view,
        name='product_gallery_delete',
    ),
    path('v1/banners/', views.banners_view, name='banners'),
    path('v1/banners/<int:pk>/delete/', views.banner_delete_view, name='banner_delete'),
    path('v1/categories/', views.categories_view, name='categories'),
    path('v1/categories/<int:pk>/delete/', views.category_delete_view, name='category_delete'),
    path('v1/orders/', views.orders_view, name='orders'),
    path('v1/orders/<int:pk>/deliver/', views.deliver_view, name='order_deliver'),
    path('v1/orders/<int:pk>/verify-otp/', views.verify_otp_view, name='order_verify_otp'),
    path('v1/orders/<int:pk>/paid/', views.mark_paid_view, name='order_paid'),
    path('v1/orders/<int:pk>/cancel/', views.cancel_order_view, name='order_cancel'),
    path('v1/money/', views.money_view, name='money'),
    path('v1/money/withdraw/', views.withdraw_view, name='withdraw'),
    path('v1/posts/', posts.posts_view, name='posts'),
    path('v1/posts/<int:pk>/', posts.post_detail_view, name='post_detail'),
    path('v1/posts/<int:pk>/delete/', posts.post_delete_view, name='post_delete'),
    path('v1/posts/<int:pk>/share/', posts.post_share_link_view, name='post_share'),
]