from django.contrib import admin
from .models import Host, HostGroup

admin.site.register(Host)
admin.site.register(HostGroup)
