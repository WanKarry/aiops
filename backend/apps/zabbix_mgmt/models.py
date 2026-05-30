from django.db import models


class ZabbixInstance(models.Model):
    """Zabbix 实例连接配置（全局单例）"""
    name = models.CharField('名称', max_length=128, default='Zabbix')
    url = models.URLField('Zabbix地址', help_text='例如 http://zabbix.wkr.com')
    username = models.CharField('用户名', max_length=128)
    password = models.CharField('密码', max_length=256)
    is_active = models.BooleanField('启用', default=True)
    created_at = models.DateTimeField('创建时间', auto_now_add=True)
    updated_at = models.DateTimeField('更新时间', auto_now=True)

    class Meta:
        db_table = 'zabbix_instance'
        verbose_name = 'Zabbix实例'
        verbose_name_plural = verbose_name

    def __str__(self):
        return f'{self.name} ({self.url})'

    @property
    def api_url(self):
        return f'{self.url.rstrip("/")}/api_jsonrpc.php'
