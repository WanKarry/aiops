from rest_framework import serializers
from .models import ZabbixInstance


class ZabbixInstanceSerializer(serializers.ModelSerializer):
    class Meta:
        model = ZabbixInstance
        fields = '__all__'
        extra_kwargs = {
            'password': {'write_only': True},
        }


class ZabbixInstanceReadSerializer(serializers.ModelSerializer):
    has_password = serializers.SerializerMethodField()

    class Meta:
        model = ZabbixInstance
        exclude = ['password']

    def get_has_password(self, obj):
        return bool(obj.password)
