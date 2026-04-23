from django.urls import path
from . import views

urlpatterns = [
    path('test/<int:host_id>/', views.test_ssh_connection, name='test_ssh'),
]
