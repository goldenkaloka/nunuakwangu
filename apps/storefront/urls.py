from django.urls import path

from . import views

app_name = 'storefront'

urlpatterns = [
    path('', views.store_home_view, name='store_home'),
    path('p/<slug:product_slug>/', views.product_detail_view, name='product_detail'),
    path('cart/add/<int:product_id>/', views.cart_add_view, name='cart_add'),
    path('cart/remove/<int:product_id>/', views.cart_remove_view, name='cart_remove'),
    path('cart/clear/', views.cart_clear_view, name='cart_clear'),
    path('checkout/', views.checkout_view, name='checkout'),
    path('order/<str:order_number>/', views.order_success_view, name='order_success'),
    path('order/<str:order_number>/verify-payment/', views.verify_payment_view, name='verify_payment'),
    path('order/<str:order_number>/confirm-receipt/', views.confirm_receipt_view, name='confirm_receipt'),
    path('track/', views.track_order_view, name='track_order'),
    path('api/tanzania/regions/', views.tanzania_regions_api, name='tanzania_regions_api'),
]
