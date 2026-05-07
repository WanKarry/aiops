from rest_framework.permissions import BasePermission


class RBACPermission(BasePermission):
    """
    基于角色的权限检查。
    在 ViewSet 上设置 rbac_perms 字典来映射 action -> 权限key。
    例如: rbac_perms = {'list': 'cmdb_view', 'create': 'cmdb_edit', 'destroy': 'cmdb_delete'}
    未映射的 action 默认放行（仅需登录）。
    超级管理员始终放行。
    """
    def has_permission(self, request, view):
        if not request.user or not request.user.is_authenticated:
            return False
        if request.user.is_superuser:
            return True
        rbac_perms = getattr(view, 'rbac_perms', {})
        action = getattr(view, 'action', None)
        required_perm = rbac_perms.get(action)
        if not required_perm:
            return True
        return request.user.has_perm_key(required_perm)
