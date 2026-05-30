from django.urls import path, include
from rest_framework.routers import DefaultRouter
from . import views

router = DefaultRouter()
router.register('instances', views.ZabbixInstanceViewSet)
router.register('hosts', views.ZabbixHostViewSet, basename='zabbix-host')

urlpatterns = [
    path('', include(router.urls)),
]
