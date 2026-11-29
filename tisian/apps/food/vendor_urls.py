from django.urls import path

from . import vendor_views as views

app_name = 'vendor'

urlpatterns = [
    path('', views.dashboard, name='dashboard'),
    path('open/', views.toggle_open, name='toggle_open'),
    path('orders/', views.orders, name='orders'),
    path('orders/<int:pk>/', views.order_detail, name='order_detail'),
    path('orders/<int:pk>/status/', views.update_order_status, name='update_order_status'),
    path('menu/', views.menu, name='menu'),
    path('menu/category/new/', views.category_create, name='category_create'),
    path('menu/category/<int:pk>/delete/', views.category_delete, name='category_delete'),
    path('menu/item/new/', views.item_create, name='item_create'),
    path('menu/item/<int:pk>/edit/', views.item_edit, name='item_edit'),
    path('menu/item/<int:pk>/delete/', views.item_delete, name='item_delete'),
    path('settings/', views.settings_view, name='settings'),
]
