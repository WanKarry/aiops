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


class RoleViewSet(viewsets.ModelViewSet):
    queryset = Role.objects.all()
    serializer_class = RoleSerializer
    permission_classes = [IsAuthenticated, RBACPermission]
    rbac_perms = {
        'list': 'role_view', 'retrieve': 'role_view',
        'create': 'role_edit', 'update': 'role_edit', 'partial_update': 'role_edit',
        'destroy': 'role_delete', 'batch_delete': 'role_delete',
    }

    def get_queryset(self):
        qs = Role.objects.all()
        search = self.request.query_params.get('search', '')
        if search:
            qs = qs.filter(name__icontains=search)
        return qs

    @action(detail=False, methods=['get'])
    def all(self, request):
        roles = Role.objects.all().values('id', 'name')
        return Response(list(roles))

    @action(detail=False, methods=['post'], url_path='batch-delete')
    def batch_delete(self, request):
        ids = request.data.get('ids', [])
        if not ids:
            return Response({'detail': '请选择要删除的项'}, status=status.HTTP_400_BAD_REQUEST)
        deleted, _ = Role.objects.filter(id__in=ids).delete()
        return Response({'deleted': deleted})


class UserViewSet(viewsets.ModelViewSet):
    queryset = User.objects.all()
    permission_classes = [IsAuthenticated, RBACPermission]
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

    def get_queryset(self):
        qs = User.objects.all()
        search = self.request.query_params.get('search', '')
        if search:
            qs = qs.filter(username__icontains=search)
        return qs

    @action(detail=False, methods=['get'])
    def all(self, request):
        users = User.objects.all().values('id', 'username')
        return Response(list(users))

    @action(detail=False, methods=['post'], url_path='batch-delete')
    def batch_delete(self, request):
        ids = request.data.get('ids', [])
        if not ids:
            return Response({'detail': '请选择要删除的项'}, status=status.HTTP_400_BAD_REQUEST)
        deleted, _ = User.objects.filter(id__in=ids).delete()
        return Response({'deleted': deleted})


class UserGroupViewSet(viewsets.ModelViewSet):
    queryset = UserGroup.objects.all()
    serializer_class = UserGroupSerializer
    permission_classes = [IsAuthenticated, RBACPermission]
    rbac_perms = {
        'list': 'usergroup_view', 'retrieve': 'usergroup_view',
        'create': 'usergroup_edit', 'update': 'usergroup_edit', 'partial_update': 'usergroup_edit',
        'destroy': 'usergroup_delete', 'batch_delete': 'usergroup_delete',
    }

    def get_queryset(self):
        qs = UserGroup.objects.all()
        search = self.request.query_params.get('search', '')
        if search:
            qs = qs.filter(name__icontains=search)
        return qs

    @action(detail=False, methods=['get'])
    def all(self, request):
        groups = UserGroup.objects.all().values('id', 'name')
        return Response(list(groups))

    @action(detail=False, methods=['post'], url_path='batch-delete')
    def batch_delete(self, request):
        ids = request.data.get('ids', [])
        if not ids:
            return Response({'detail': '请选择要删除的项'}, status=status.HTTP_400_BAD_REQUEST)
        deleted, _ = UserGroup.objects.filter(id__in=ids).delete()
        return Response({'deleted': deleted})
