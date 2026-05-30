from rest_framework import serializers
from .models import ElasticsearchCluster


class ESClusterSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, required=False, allow_blank=True)

    class Meta:
        model = ElasticsearchCluster
        fields = ['id', 'name', 'hosts', 'username', 'password', 'kibana_url',
                  'is_active', 'created_at', 'updated_at']
        read_only_fields = ['created_at', 'updated_at']

    def update(self, instance, validated_data):
        # 密码留空不修改
        if 'password' in validated_data and not validated_data['password']:
            validated_data.pop('password')
        return super().update(instance, validated_data)


class ESClusterReadSerializer(serializers.ModelSerializer):
    class Meta:
        model = ElasticsearchCluster
        fields = ['id', 'name', 'hosts', 'username', 'kibana_url', 'is_active',
                  'created_at', 'updated_at']
