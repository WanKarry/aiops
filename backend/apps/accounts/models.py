from django.contrib.auth.models import AbstractUser
from django.db import models


# 平台所有可分配权限定义
ALL_PERMISSIONS = {
    'user_view':       '用户管理 - 查看',
    'user_edit':       '用户管理 - 编辑',
    'user_delete':     '用户管理 - 删除',
    'usergroup_view':  '用户组 - 查看',
    'usergroup_edit':  '用户组 - 编辑',
    'usergroup_delete': '用户组 - 删除',
    'role_view':       '角色管理 - 查看',
    'role_edit':       '角色管理 - 编辑',
    'role_delete':     '角色管理 - 删除',
    'cmdb_view':       'CMDB - 查看',
    'cmdb_edit':       'CMDB - 编辑',
    'cmdb_delete':     'CMDB - 删除',
    'terminal_use':    'SSH终端 - 使用',
    'ansible_view':    'Ansible - 查看',
    'ansible_edit':    'Ansible - 编辑',
    'ansible_delete':  'Ansible - 删除',
    'ansible_execute': 'Ansible - 执行',
    'gitlab_view':     'GitLab - 查看',
    'gitlab_edit':     'GitLab - 编辑',
    'db_view':         '数据库 - 查看',
    'db_edit':         '数据库 - 编辑',
    'db_admin':        '数据库 - 管理(启停)',
    'sql_audit_view':    'SQL审核 - 查看',
    'sql_audit_submit':  'SQL审核 - 提交',
    'sql_audit_review':  'SQL审核 - 审核',
    'sql_audit_execute': 'SQL审核 - 执行',
    'jenkins_view':      'Jenkins - 查看',
    'jenkins_edit':      'Jenkins - 编辑',
    'jenkins_execute':   'Jenkins - 执行构建',
    'zabbix_view':       'Zabbix - 查看',
    'zabbix_edit':       'Zabbix - 编辑',
    'es_view':           'Elasticsearch - 查看',
    'es_edit':           'Elasticsearch - 编辑',
    'docker_view':       'Docker - 查看',
    'docker_edit':       'Docker - 编辑',
}


class Role(models.Model):
    name = models.CharField('角色名称', max_length=128, unique=True)
    permissions = models.JSONField('权限列表', default=list, blank=True,
                                   help_text='权限key列表，如 ["user_view","cmdb_edit"]')
    description = models.TextField('描述', blank=True, default='')
    created_at = models.DateTimeField('创建时间', auto_now_add=True)
    updated_at = models.DateTimeField('更新时间', auto_now=True)

    class Meta:
        db_table = 'role'
        verbose_name = '角色'
        ordering = ['-created_at']

    def __str__(self):
        return self.name


class UserGroup(models.Model):
    name = models.CharField('组名', max_length=128, unique=True)
    description = models.TextField('描述', blank=True, default='')
    created_at = models.DateTimeField('创建时间', auto_now_add=True)
    updated_at = models.DateTimeField('更新时间', auto_now=True)

    class Meta:
        db_table = 'user_group'
        verbose_name = '用户组'
        verbose_name_plural = verbose_name
        ordering = ['-created_at']

    def __str__(self):
        return self.name


class User(AbstractUser):
    phone = models.CharField('手机号', max_length=20, blank=True, default='')
    avatar = models.CharField('头像URL', max_length=500, blank=True, default='')
    groups_custom = models.ManyToManyField(
        UserGroup, verbose_name='所属用户组', blank=True, related_name='users'
    )
    role = models.ForeignKey(
        Role, verbose_name='角色', on_delete=models.SET_NULL,
        null=True, blank=True, related_name='users'
    )
    created_at = models.DateTimeField('创建时间', auto_now_add=True)
    updated_at = models.DateTimeField('更新时间', auto_now=True)

    class Meta:
        db_table = 'user'
        verbose_name = '用户'
        verbose_name_plural = verbose_name
        ordering = ['-created_at']

    def __str__(self):
        return self.username

    def get_permissions(self):
        """返回用户的权限列表。超级管理员拥有所有权限。"""
        if self.is_superuser:
            return list(ALL_PERMISSIONS.keys())
        if self.role:
            return self.role.permissions or []
        return []

    def has_perm_key(self, perm_key):
        if self.is_superuser:
            return True
        return perm_key in self.get_permissions()
