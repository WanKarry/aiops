from django.db import models


class GitLabInstance(models.Model):
    """GitLab 实例连接配置（全局单例）"""
    name = models.CharField('名称', max_length=128, default='GitLab')
    url = models.URLField('GitLab地址', help_text='例如 http://10.0.0.91')
    private_token = models.CharField('Private Token', max_length=256)
    is_active = models.BooleanField('启用', default=True)
    created_at = models.DateTimeField('创建时间', auto_now_add=True)
    updated_at = models.DateTimeField('更新时间', auto_now=True)

    class Meta:
        db_table = 'gitlab_instance'
        verbose_name = 'GitLab实例'
        verbose_name_plural = verbose_name

    def __str__(self):
        return f'{self.name} ({self.url})'

    @property
    def api_url(self):
        return f'{self.url.rstrip("/")}/api/v4'
