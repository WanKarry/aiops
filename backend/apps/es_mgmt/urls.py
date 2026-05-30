from django.urls import path, include
from rest_framework.routers import DefaultRouter
from . import views

router = DefaultRouter()
router.register('clusters', views.ESClusterViewSet)
router.register('manage', views.ESManageViewSet, basename='es-manage')
router.register('kibana', views.KibanaViewSet, basename='kibana')

urlpatterns = [
    path('', include(router.urls)),
]
