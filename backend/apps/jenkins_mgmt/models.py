from django.db import models


class JenkinsInstance(models.Model):
    """Jenkins 实例连接配置（全局单例）"""
    name = models.CharField('名称', max_length=128, default='Jenkins')
    url = models.URLField('Jenkins地址', help_text='例如 http://10.0.0.92:8080')
    username = models.CharField('用户名', max_length=128)
    password = models.CharField('密码/API Token', max_length=256)
    is_active = models.BooleanField('启用', default=True)
    created_at = models.DateTimeField('创建时间', auto_now_add=True)
    updated_at = models.DateTimeField('更新时间', auto_now=True)

    class Meta:
        db_table = 'jenkins_instance'
        verbose_name = 'Jenkins实例'
        verbose_name_plural = verbose_name

    def __str__(self):
        return f'{self.name} ({self.url})'

    @property
    def base_url(self):
        return self.url.rstrip('/')
