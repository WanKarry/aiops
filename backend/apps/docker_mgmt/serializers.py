from rest_framework import serializers
from .models import DockerHost


class DockerHostSerializer(serializers.ModelSerializer):
    ssh_password = serializers.CharField(write_only=True, required=False, allow_blank=True)

    class Meta:
        model = DockerHost
        fields = ['id', 'name', 'ip', 'ssh_port', 'ssh_user', 'ssh_password',
                  'is_active', 'created_at', 'updated_at']
        read_only_fields = ['created_at', 'updated_at']

    def update(self, instance, validated_data):
        if 'ssh_password' in validated_data and not validated_data['ssh_password']:
            validated_data.pop('ssh_password')
        return super().update(instance, validated_data)


class DockerHostReadSerializer(serializers.ModelSerializer):
    class Meta:
        model = DockerHost
        fields = ['id', 'name', 'ip', 'ssh_port', 'ssh_user',
                  'is_active', 'created_at', 'updated_at']
