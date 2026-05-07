from rest_framework import serializers
from django.contrib.auth import get_user_model
from .models import UserGroup, Role

User = get_user_model()


class RoleSerializer(serializers.ModelSerializer):
    user_count = serializers.SerializerMethodField()

    class Meta:
        model = Role
        fields = ['id', 'name', 'permissions', 'description', 'user_count', 'created_at', 'updated_at']
        read_only_fields = ['created_at', 'updated_at']

    def get_user_count(self, obj):
        return obj.users.count()


class RegisterSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, min_length=6)
    password_confirm = serializers.CharField(write_only=True, min_length=6)

    class Meta:
        model = User
        fields = ['id', 'username', 'email', 'password', 'password_confirm', 'phone']

    def validate(self, attrs):
        if attrs['password'] != attrs.pop('password_confirm'):
            raise serializers.ValidationError({'password_confirm': '两次密码不一致'})
        return attrs

    def create(self, validated_data):
        user = User.objects.create_user(**validated_data)
        return user


class UserSerializer(serializers.ModelSerializer):
    groups_custom = serializers.PrimaryKeyRelatedField(
        queryset=UserGroup.objects.all(), many=True, required=False
    )
    groups_custom_names = serializers.SerializerMethodField()
    role_name = serializers.CharField(source='role.name', read_only=True, default='')
    permissions = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = [
            'id', 'username', 'email', 'phone', 'is_active', 'is_superuser',
            'groups_custom', 'groups_custom_names', 'role', 'role_name',
            'permissions', 'created_at', 'updated_at',
        ]
        read_only_fields = ['created_at', 'updated_at']

    def get_groups_custom_names(self, obj):
        return [g.name for g in obj.groups_custom.all()]

    def get_permissions(self, obj):
        return obj.get_permissions()


class UserCreateSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, min_length=6)
    groups_custom = serializers.PrimaryKeyRelatedField(
        queryset=UserGroup.objects.all(), many=True, required=False
    )

    class Meta:
        model = User
        fields = [
            'id', 'username', 'email', 'phone', 'password',
            'is_active', 'is_superuser', 'groups_custom', 'role',
        ]

    def create(self, validated_data):
        groups = validated_data.pop('groups_custom', [])
        password = validated_data.pop('password')
        user = User(**validated_data)
        user.set_password(password)
        user.save()
        if groups:
            user.groups_custom.set(groups)
        return user


class UserUpdateSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, min_length=6, required=False)
    groups_custom = serializers.PrimaryKeyRelatedField(
        queryset=UserGroup.objects.all(), many=True, required=False
    )

    class Meta:
        model = User
        fields = [
            'id', 'username', 'email', 'phone', 'password',
            'is_active', 'is_superuser', 'groups_custom', 'role',
        ]

    def update(self, instance, validated_data):
        password = validated_data.pop('password', None)
        groups = validated_data.pop('groups_custom', None)
        for attr, value in validated_data.items():
            setattr(instance, attr, value)
        if password:
            instance.set_password(password)
        instance.save()
        if groups is not None:
            instance.groups_custom.set(groups)
        return instance


class UserGroupSerializer(serializers.ModelSerializer):
    user_count = serializers.SerializerMethodField()

    class Meta:
        model = UserGroup
        fields = ['id', 'name', 'description', 'user_count', 'created_at', 'updated_at']
        read_only_fields = ['created_at', 'updated_at']

    def get_user_count(self, obj):
        return obj.users.count()
