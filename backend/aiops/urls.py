from django.contrib import admin
from django.urls import path, include

urlpatterns = [
    path('admin/', admin.site.urls),
    path('api/accounts/', include('apps.accounts.urls')),
    path('api/cmdb/', include('apps.cmdb.urls')),
    path('api/terminal/', include('apps.terminal.urls')),
    path('api/ansible/', include('apps.ansible_mgmt.urls')),
]
