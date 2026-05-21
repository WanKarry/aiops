from django.db import models
from django.conf import settings


class DatabaseInstance(models.Model):
    """数据库实例"""
    DB_TYPES = [
        ('mysql', 'MySQL'),
        ('postgresql', 'PostgreSQL'),
    ]

    name = models.CharField('实例名称', max_length=128)
    db_type = models.CharField('数据库类型', max_length=20, choices=DB_TYPES, default='mysql')
    host = models.CharField('主机地址', max_length=256)
    port = models.IntegerField('端口', default=3306)
    admin_user = models.CharField('管理员用户', max_length=128, default='root')
    admin_password = models.CharField('管理员密码', max_length=256, blank=True, default='')
    # SSH 信息 - 用于启停数据库服务
    ssh_host = models.CharField('SSH主机', max_length=256, blank=True, default='',
                                help_text='留空则与数据库主机相同')
    ssh_port = models.IntegerField('SSH端口', default=22)
    ssh_user = models.CharField('SSH用户', max_length=128, blank=True, default='root')
    ssh_password = models.CharField('SSH密码', max_length=256, blank=True, default='')
    description = models.TextField('描述', blank=True, default='')
    created_at = models.DateTimeField('创建时间', auto_now_add=True)
    updated_at = models.DateTimeField('更新时间', auto_now=True)

    class Meta:
        db_table = 'database_instance'
        verbose_name = '数据库实例'
        verbose_name_plural = verbose_name
        ordering = ['-created_at']

    def __str__(self):
        return f'{self.name} ({self.db_type}://{self.host}:{self.port})'

    @property
    def effective_ssh_host(self):
        return self.ssh_host or self.host


class SQLAuditOrder(models.Model):
    """SQL审核工单"""
    STATUS_CHOICES = [
        ('pending', '待审核'),
        ('approved', '已通过'),
        ('rejected', '已驳回'),
        ('executed', '已执行'),
        ('failed', '执行失败'),
    ]

    title = models.CharField('工单标题', max_length=256)
    instance = models.ForeignKey(DatabaseInstance, on_delete=models.CASCADE,
                                 verbose_name='目标实例', related_name='audit_orders')
    database = models.CharField('目标数据库', max_length=128)
    sql_content = models.TextField('SQL内容')
    status = models.CharField('状态', max_length=20, choices=STATUS_CHOICES, default='pending')
    submitter = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE,
                                  verbose_name='提交人', related_name='submitted_sql_orders')
    reviewer = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL,
                                 verbose_name='审核人', related_name='reviewed_sql_orders',
                                 null=True, blank=True)
    review_comment = models.TextField('审核意见', blank=True, default='')
    review_time = models.DateTimeField('审核时间', null=True, blank=True)
    execute_time = models.DateTimeField('执行时间', null=True, blank=True)
    execute_result = models.TextField('执行结果', blank=True, default='')
    created_at = models.DateTimeField('创建时间', auto_now_add=True)
    updated_at = models.DateTimeField('更新时间', auto_now=True)

    class Meta:
        db_table = 'sql_audit_order'
        verbose_name = 'SQL审核工单'
        verbose_name_plural = verbose_name
        ordering = ['-created_at']

    def __str__(self):
        return f'[{self.get_status_display()}] {self.title}'
