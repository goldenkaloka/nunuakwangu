from django.urls import path

from . import views

app_name = 'gateways'

urlpatterns = [
    # MalipoPay Webhook Endpoint
    path('malipopay/webhook/', views.malipopay_webhook, name='malipopay_webhook'),
    # WisoPay Webhook Endpoint
    path('wisopay/webhook/', views.wisopay_webhook, name='wisopay_webhook'),
]
