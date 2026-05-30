from rest_framework import serializers
from .models import Host, HostGroup


class HostGroupSerializer(serializers.ModelSerializer):
    host_count = serializers.SerializerMethodField()

    class Meta:
        model = HostGroup
        fields = ['id', 'name', 'description', 'host_count', 'created_at', 'updated_at']
        read_only_fields = ['created_at', 'updated_at']

    def get_host_count(self, obj):
        return obj.hosts.count()


class HostSerializer(serializers.ModelSerializer):
    groups = serializers.PrimaryKeyRelatedField(
        queryset=HostGroup.objects.all(), many=True, required=False
    )
    group_names = serializers.SerializerMethodField()
    status_display = serializers.SerializerMethodField()

    class Meta:
        model = Host
        fields = [
            'id', 'hostname', 'ip_address', 'port', 'os_type',
            'cpu', 'memory', 'disk', 'status', 'status_display',
            'ssh_user', 'ssh_password', 'ssh_key',
            'description', 'groups', 'group_names',
            'zabbix_host_id',
            'created_at', 'updated_at',
        ]
        read_only_fields = ['created_at', 'updated_at']
        extra_kwargs = {
            'ssh_password': {'write_only': True},
            'ssh_key': {'write_only': True},
        }

    def get_group_names(self, obj):
        return [g.name for g in obj.groups.all()]

    def get_status_display(self, obj):
        return obj.get_status_display()
