from django.urls import path

from . import views

app_name = 'rides'

urlpatterns = [
    path('', views.request_ride, name='request'),
    path('r/<str:token>/', views.track, name='track'),
    path('r/<str:token>/status/', views.status, name='status'),
    path('r/<str:token>/cancel/', views.cancel, name='cancel'),
    path('drive/', views.drive, name='drive'),
    path('drive/online/', views.toggle_online, name='toggle_online'),
    path('drive/<int:pk>/accept/', views.accept, name='accept'),
    path('drive/<int:pk>/status/', views.driver_status, name='driver_status'),
]
