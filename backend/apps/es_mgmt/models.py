from django.db import models


class ElasticsearchCluster(models.Model):
    """Elasticsearch 集群连接配置"""
    name = models.CharField('集群名称', max_length=128, default='ES Cluster')
    hosts = models.TextField('节点地址', help_text='多个节点用逗号分隔，如 http://10.0.0.81:9200,http://10.0.0.82:9200')
    username = models.CharField('用户名', max_length=128, blank=True, default='')
    password = models.CharField('密码', max_length=256, blank=True, default='')
    kibana_url = models.URLField('Kibana地址', blank=True, default='',
                                  help_text='例如 http://10.0.0.86:5601')
    is_active = models.BooleanField('启用', default=True)
    created_at = models.DateTimeField('创建时间', auto_now_add=True)
    updated_at = models.DateTimeField('更新时间', auto_now=True)

    class Meta:
        db_table = 'es_cluster'
        verbose_name = 'ES集群'
        verbose_name_plural = verbose_name

    def __str__(self):
        return self.name

    @property
    def host_list(self):
        """返回解析后的节点列表"""
        return [h.strip() for h in self.hosts.split(',') if h.strip()]
