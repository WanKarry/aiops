from django.urls import path, include
from rest_framework.routers import DefaultRouter
from . import views

router = DefaultRouter()
router.register('instances', views.DatabaseInstanceViewSet)
router.register('sql-audit', views.SQLAuditOrderViewSet)

urlpatterns = [
    path('', include(router.urls)),
]
