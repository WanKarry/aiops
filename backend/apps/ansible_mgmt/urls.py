from django.urls import path, include
from rest_framework.routers import DefaultRouter
from . import views

router = DefaultRouter()
router.register('ansible-hosts', views.AnsibleHostViewSet)
router.register('credentials', views.CredentialViewSet)
router.register('inventories', views.InventoryViewSet)
router.register('playbooks', views.PlaybookViewSet)
router.register('executions', views.TaskExecutionViewSet)

urlpatterns = [
    path('', include(router.urls)),
]
