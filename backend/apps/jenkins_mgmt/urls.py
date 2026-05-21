from django.urls import path, include
from rest_framework.routers import DefaultRouter
from . import views

router = DefaultRouter()
router.register('instances', views.JenkinsInstanceViewSet)
router.register('jobs', views.JenkinsJobViewSet, basename='jenkins-job')

urlpatterns = [
    path('', include(router.urls)),
]
