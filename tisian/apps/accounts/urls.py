from django.urls import path

from . import views

app_name = 'accounts'

urlpatterns = [
    path('login/', views.login_view, name='login'),
    path('logout/', views.logout_view, name='logout'),
    path('register/restaurant/', views.register_restaurant, name='register_restaurant'),
    path('register/driver/', views.register_driver, name='register_driver'),
]
