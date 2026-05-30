from django.contrib import admin
from django.urls import path, include

urlpatterns = [
    path('admin/', admin.site.urls),
    path('api/accounts/', include('apps.accounts.urls')),
    path('api/cmdb/', include('apps.cmdb.urls')),
    path('api/terminal/', include('apps.terminal.urls')),
    path('api/ansible/', include('apps.ansible_mgmt.urls')),
    path('api/gitlab/', include('apps.gitlab_mgmt.urls')),
    path('api/db/', include('apps.db_mgmt.urls')),
    path('api/jenkins/', include('apps.jenkins_mgmt.urls')),
    path('api/zabbix/', include('apps.zabbix_mgmt.urls')),
    path('api/es/', include('apps.es_mgmt.urls')),
    path('api/docker/', include('apps.docker_mgmt.urls')),
]
