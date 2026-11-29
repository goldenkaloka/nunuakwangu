from django.urls import path

from . import views

app_name = 'food'

urlpatterns = [
    path('', views.restaurant_list, name='list'),
    path('r/<slug:slug>/', views.restaurant_detail, name='restaurant'),
    path('cart/add/<int:item_id>/', views.cart_add, name='cart_add'),
    path('cart/update/<int:item_id>/', views.cart_update, name='cart_update'),
    path('cart/remove/<int:item_id>/', views.cart_remove, name='cart_remove'),
    path('checkout/', views.checkout, name='checkout'),
    path('o/<str:token>/', views.order_track, name='order_track'),
    path('o/<str:token>/status/', views.order_status, name='order_status'),
    path('o/<str:token>/cancel/', views.order_cancel, name='order_cancel'),
]
