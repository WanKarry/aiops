from django.urls import path, include
from rest_framework.routers import DefaultRouter
from . import views

router = DefaultRouter()
router.register('hosts', views.HostViewSet, basename='host')
router.register('hostgroups', views.HostGroupViewSet, basename='hostgroup')

urlpatterns = [
    path('', include(router.urls)),
]
