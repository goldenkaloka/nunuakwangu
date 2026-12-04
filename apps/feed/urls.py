from django.urls import path

from . import views

app_name = 'feed'

urlpatterns = [
    path('', views.home_view, name='home'),
    path('feed/more/', views.load_more_view, name='load_more'),
    path('feed/latest/', views.latest_post_view, name='latest_post'),
    path('gundua/', views.explore_view, name='explore'),
    path('tafuta/', views.search_view, name='search'),
    path('post/<int:pk>/', views.post_detail_view, name='post_detail'),
    path('duka/<slug:slug>/', views.store_profile_view, name='store_profile'),
    path('post/<int:pk>/comment/', views.comment_create_view, name='comment_create'),
    path('post/<int:pk>/like/', views.like_toggle_view, name='like_toggle'),
    path('post/<int:pk>/save/', views.save_toggle_view, name='save_toggle'),
    path('duka/<slug:slug>/follow/', views.follow_toggle_view, name='follow_toggle'),
]
