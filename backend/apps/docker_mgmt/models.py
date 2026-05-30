from django.db import models


class DockerHost(models.Model):
    """Docker 主机连接配置"""
    name = models.CharField('主机名称', max_length=128)
    ip = models.GenericIPAddressField('IP地址')
    ssh_port = models.IntegerField('SSH端口', default=22)
    ssh_user = models.CharField('SSH用户名', max_length=64, default='root')
    ssh_password = models.CharField('SSH密码', max_length=256, default='')
    is_active = models.BooleanField('启用', default=True)
    created_at = models.DateTimeField('创建时间', auto_now_add=True)
    updated_at = models.DateTimeField('更新时间', auto_now=True)

    class Meta:
        db_table = 'docker_host'
        verbose_name = 'Docker主机'
        verbose_name_plural = verbose_name
        ordering = ['name']

    def __str__(self):
        return f'{self.name} ({self.ip})'
