from django.db import models


class HostGroup(models.Model):
    name = models.CharField('主机组名', max_length=128, unique=True)
    description = models.TextField('描述', blank=True, default='')
    created_at = models.DateTimeField('创建时间', auto_now_add=True)
    updated_at = models.DateTimeField('更新时间', auto_now=True)

    class Meta:
        db_table = 'host_group'
        verbose_name = '主机组'
        verbose_name_plural = verbose_name
        ordering = ['-created_at']

    def __str__(self):
        return self.name


class Host(models.Model):
    STATUS_CHOICES = (
        ('online', '在线'),
        ('offline', '离线'),
        ('maintenance', '维护中'),
    )
    hostname = models.CharField('主机名', max_length=128)
    ip_address = models.GenericIPAddressField('IP地址', unique=True)
    port = models.IntegerField('SSH端口', default=22)
    os_type = models.CharField('操作系统', max_length=64, blank=True, default='Linux')
    cpu = models.CharField('CPU', max_length=128, blank=True, default='')
    memory = models.CharField('内存', max_length=64, blank=True, default='')
    disk = models.CharField('磁盘', max_length=128, blank=True, default='')
    status = models.CharField('状态', max_length=20, choices=STATUS_CHOICES, default='offline')
    ssh_user = models.CharField('SSH用户名', max_length=64, default='root')
    ssh_password = models.CharField('SSH密码', max_length=256, blank=True, default='')
    ssh_key = models.TextField('SSH私钥', blank=True, default='')
    description = models.TextField('描述', blank=True, default='')
    zabbix_host_id = models.CharField('Zabbix主机ID', max_length=64, blank=True, default='',
                                      help_text='关联的Zabbix hostid')
    groups = models.ManyToManyField(HostGroup, verbose_name='所属主机组', blank=True, related_name='hosts')
    created_at = models.DateTimeField('创建时间', auto_now_add=True)
    updated_at = models.DateTimeField('更新时间', auto_now=True)

    class Meta:
        db_table = 'host'
        verbose_name = '主机'
        verbose_name_plural = verbose_name
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.hostname}({self.ip_address})"
