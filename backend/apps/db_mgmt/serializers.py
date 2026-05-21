from rest_framework import serializers
from .models import DatabaseInstance, SQLAuditOrder


class DatabaseInstanceSerializer(serializers.ModelSerializer):
    class Meta:
        model = DatabaseInstance
        fields = '__all__'
        extra_kwargs = {
            'admin_password': {'write_only': True},
            'ssh_password': {'write_only': True},
        }


class DatabaseInstanceReadSerializer(serializers.ModelSerializer):
    has_password = serializers.SerializerMethodField()
    has_ssh_password = serializers.SerializerMethodField()

    class Meta:
        model = DatabaseInstance
        exclude = ['admin_password', 'ssh_password']

    def get_has_password(self, obj):
        return bool(obj.admin_password)

    def get_has_ssh_password(self, obj):
        return bool(obj.ssh_password)


class SQLAuditOrderSerializer(serializers.ModelSerializer):
    submitter_name = serializers.CharField(source='submitter.username', read_only=True)
    reviewer_name = serializers.CharField(source='reviewer.username', read_only=True, default=None)
    instance_name = serializers.CharField(source='instance.name', read_only=True)
    status_display = serializers.CharField(source='get_status_display', read_only=True)

    class Meta:
        model = SQLAuditOrder
        fields = '__all__'
        read_only_fields = ['submitter', 'reviewer', 'review_time', 'execute_time',
                            'execute_result', 'status']


class SQLAuditOrderCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = SQLAuditOrder
        fields = ['title', 'instance', 'database', 'sql_content']
