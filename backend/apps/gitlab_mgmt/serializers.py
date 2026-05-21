from rest_framework import serializers
from .models import GitLabInstance


class GitLabInstanceSerializer(serializers.ModelSerializer):
    class Meta:
        model = GitLabInstance
        fields = '__all__'
        extra_kwargs = {
            'private_token': {'write_only': True},
        }


class GitLabInstanceReadSerializer(serializers.ModelSerializer):
    """不返回 token 的序列化器"""
    has_token = serializers.SerializerMethodField()

    class Meta:
        model = GitLabInstance
        exclude = ['private_token']

    def get_has_token(self, obj):
        return bool(obj.private_token)
