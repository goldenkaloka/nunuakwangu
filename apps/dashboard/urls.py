from django.urls import path

from . import views

app_name = 'dashboard'

urlpatterns = [
    path('', views.overview_view, name='overview'),
    
    # Products
    path('products/', views.products_list_view, name='products_list'),
    path('products/add/', views.product_create_view, name='product_create'),
    path('products/<int:pk>/edit/', views.product_edit_view, name='product_edit'),
    path('products/<int:pk>/delete/', views.product_delete_view, name='product_delete'),

    # Categories
    path('categories/', views.categories_list_view, name='categories_list'),
    path('categories/<int:pk>/delete/', views.category_delete_view, name='category_delete'),

    # Banners
    path('banners/', views.banners_list_view, name='banners_list'),
    path('banners/add/', views.banner_create_view, name='banner_create'),
    path('banners/<int:pk>/delete/', views.banner_delete_view, name='banner_delete'),

    # Orders
    path('orders/', views.orders_list_view, name='orders_list'),
    path('orders/<int:pk>/', views.order_detail_view, name='order_detail'),

    # Wallet & Payouts (1.5% Settlement)
    path('payouts/', views.payouts_view, name='payouts'),

    # Subscription & Trial
    path('subscription/', views.subscription_view, name='subscription'),

    # Storefront appearance (buyer experience chosen by the seller)
    path('appearance/', views.appearance_view, name='appearance'),
    path('appearance/preview/<str:key>/', views.appearance_preview_view, name='appearance_preview'),

    # Settings
    path('settings/', views.settings_view, name='settings'),

    # PWA Endpoints
    path('manifest.json', views.manifest_view, name='manifest'),
    path('sw.js', views.service_worker_view, name='service_worker'),
    path('offline/', views.offline_view, name='offline'),
]
