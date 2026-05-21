from rest_framework import serializers
from .models import JenkinsInstance


class JenkinsInstanceSerializer(serializers.ModelSerializer):
    class Meta:
        model = JenkinsInstance
        fields = '__all__'
        extra_kwargs = {
            'password': {'write_only': True},
        }


class JenkinsInstanceReadSerializer(serializers.ModelSerializer):
    has_password = serializers.SerializerMethodField()

    class Meta:
        model = JenkinsInstance
        exclude = ['password']

    def get_has_password(self, obj):
        return bool(obj.password)
