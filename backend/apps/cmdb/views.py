from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated

from .models import Host, HostGroup
from .serializers import HostSerializer, HostGroupSerializer


class HostViewSet(viewsets.ModelViewSet):
    queryset = Host.objects.all()
    serializer_class = HostSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        qs = Host.objects.all()
        search = self.request.query_params.get('search', '')
        if search:
            qs = qs.filter(hostname__icontains=search) | qs.filter(ip_address__icontains=search)
        group_id = self.request.query_params.get('group', '')
        if group_id:
            qs = qs.filter(groups__id=group_id)
        status_filter = self.request.query_params.get('status', '')
        if status_filter:
            qs = qs.filter(status=status_filter)
        return qs.distinct()

    @action(detail=False, methods=['get'])
    def all(self, request):
        hosts = Host.objects.all().values('id', 'hostname', 'ip_address')
        return Response(list(hosts))


class HostGroupViewSet(viewsets.ModelViewSet):
    queryset = HostGroup.objects.all()
    serializer_class = HostGroupSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        qs = HostGroup.objects.all()
        search = self.request.query_params.get('search', '')
        if search:
            qs = qs.filter(name__icontains=search)
        return qs

    @action(detail=False, methods=['get'])
    def all(self, request):
        groups = HostGroup.objects.all().values('id', 'name')
        return Response(list(groups))
