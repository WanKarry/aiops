from django.urls import path, include
from rest_framework.routers import DefaultRouter
from . import views

router = DefaultRouter()
router.register('hosts', views.DockerHostViewSet)
router.register('containers', views.ContainerViewSet, basename='docker-containers')
router.register('images', views.ImageViewSet, basename='docker-images')

urlpatterns = [
    path('', include(router.urls)),
]
