from rest_framework import viewsets, status, permissions
from rest_framework.decorators import api_view, permission_classes, action
from rest_framework.response import Response
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework_simplejwt.tokens import RefreshToken
from django.contrib.auth import get_user_model

from .models import UserGroup, Role, ALL_PERMISSIONS
from .serializers import (
    RegisterSerializer, UserSerializer, UserCreateSerializer,
    UserUpdateSerializer, UserGroupSerializer, RoleSerializer,
)
from .permissions import RBACPermission
from apps.common.mixins import CrudMixin

User = get_user_model()


@api_view(['POST'])
@permission_classes([AllowAny])
def register(request):
    serializer = RegisterSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    user = serializer.save()
    refresh = RefreshToken.for_user(user)
    return Response({
        'user': UserSerializer(user).data,
        'access': str(refresh.access_token),
        'refresh': str(refresh),
    }, status=status.HTTP_201_CREATED)


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def profile(request):
    return Response(UserSerializer(request.user).data)


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def all_permissions(request):
    """返回平台所有可分配权限的定义"""
    result = [{'key': k, 'label': v} for k, v in ALL_PERMISSIONS.items()]
    return Response(result)


class RoleViewSet(CrudMixin, viewsets.ModelViewSet):
    queryset = Role.objects.all()
    serializer_class = RoleSerializer
    permission_classes = [IsAuthenticated, RBACPermission]
    search_fields = ['name']
    rbac_perms = {
        'list': 'role_view', 'retrieve': 'role_view',
        'create': 'role_edit', 'update': 'role_edit', 'partial_update': 'role_edit',
        'destroy': 'role_delete', 'batch_delete': 'role_delete',
    }


class UserViewSet(CrudMixin, viewsets.ModelViewSet):
    queryset = User.objects.all()
    permission_classes = [IsAuthenticated, RBACPermission]
    search_fields = ['username']
    all_values = ['id', 'username']
    rbac_perms = {
        'list': 'user_view', 'retrieve': 'user_view',
        'create': 'user_edit', 'update': 'user_edit', 'partial_update': 'user_edit',
        'destroy': 'user_delete', 'batch_delete': 'user_delete',
    }

    def get_serializer_class(self):
        if self.action == 'create':
            return UserCreateSerializer
        if self.action in ('update', 'partial_update'):
            return UserUpdateSerializer
        return UserSerializer


class UserGroupViewSet(CrudMixin, viewsets.ModelViewSet):
    queryset = UserGroup.objects.all()
    serializer_class = UserGroupSerializer
    permission_classes = [IsAuthenticated, RBACPermission]
    search_fields = ['name']
    rbac_perms = {
        'list': 'usergroup_view', 'retrieve': 'usergroup_view',
        'create': 'usergroup_edit', 'update': 'usergroup_edit', 'partial_update': 'usergroup_edit',
        'destroy': 'usergroup_delete', 'batch_delete': 'usergroup_delete',
    }
