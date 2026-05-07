from django.db import models


class AnsibleHost(models.Model):
    """Ansible控制节点"""
    name = models.CharField('名称', max_length=128)
    ip_address = models.GenericIPAddressField('IP地址')
    port = models.IntegerField('SSH端口', default=22)
    ssh_user = models.CharField('SSH用户名', max_length=64, default='root')
    ssh_password = models.CharField('SSH密码', max_length=256, blank=True, default='')
    ssh_key = models.TextField('SSH私钥', blank=True, default='')
    ansible_path = models.CharField('Ansible路径', max_length=256, default='/usr/local/bin/ansible')
    playbook_path = models.CharField('Playbook路径', max_length=256, default='/usr/local/bin/ansible-playbook')
    STATUS_CHOICES = (
        ('online', '在线'),
        ('offline', '离线'),
    )
    status = models.CharField('状态', max_length=20, choices=STATUS_CHOICES, default='offline')
    description = models.TextField('描述', blank=True, default='')
    created_at = models.DateTimeField('创建时间', auto_now_add=True)
    updated_at = models.DateTimeField('更新时间', auto_now=True)

    class Meta:
        db_table = 'ansible_host'
        verbose_name = 'Ansible控制节点'
        ordering = ['-created_at']

    def __str__(self):
        return f'{self.name} ({self.ip_address})'


class Credential(models.Model):
    """凭据管理"""
    TYPE_CHOICES = (
        ('password', '密码'),
        ('key', '密钥'),
    )
    name = models.CharField('凭据名称', max_length=128)
    credential_type = models.CharField('类型', max_length=20, choices=TYPE_CHOICES, default='password')
    username = models.CharField('用户名', max_length=64, default='root')
    password = models.CharField('密码', max_length=256, blank=True, default='')
    private_key = models.TextField('私钥', blank=True, default='')
    description = models.TextField('描述', blank=True, default='')
    created_at = models.DateTimeField('创建时间', auto_now_add=True)
    updated_at = models.DateTimeField('更新时间', auto_now=True)

    class Meta:
        db_table = 'ansible_credential'
        verbose_name = '凭据'
        ordering = ['-created_at']

    def __str__(self):
        return self.name


class Inventory(models.Model):
    """主机清单"""
    SOURCE_CHOICES = (
        ('manual', '手动编写'),
        ('sync', '从主机同步'),
        ('cmdb', '从CMDB生成'),
    )
    name = models.CharField('清单名称', max_length=128)
    source_type = models.CharField('来源类型', max_length=20, choices=SOURCE_CHOICES, default='manual')
    content = models.TextField('清单内容', blank=True, default='')
    ansible_host = models.ForeignKey(
        AnsibleHost, on_delete=models.SET_NULL, null=True, blank=True,
        verbose_name='同步来源节点', related_name='inventories'
    )
    description = models.TextField('描述', blank=True, default='')
    created_at = models.DateTimeField('创建时间', auto_now_add=True)
    updated_at = models.DateTimeField('更新时间', auto_now=True)

    class Meta:
        db_table = 'ansible_inventory'
        verbose_name = '主机清单'
        ordering = ['-created_at']

    def __str__(self):
        return self.name


class Playbook(models.Model):
    """Playbook"""
    TYPE_CHOICES = (
        ('preset', '预设'),
        ('custom', '自定义'),
    )
    name = models.CharField('名称', max_length=128)
    playbook_type = models.CharField('类型', max_length=20, choices=TYPE_CHOICES, default='custom')
    content = models.TextField('内容', blank=True, default='')
    description = models.TextField('描述', blank=True, default='')
    created_at = models.DateTimeField('创建时间', auto_now_add=True)
    updated_at = models.DateTimeField('更新时间', auto_now=True)

    class Meta:
        db_table = 'ansible_playbook'
        verbose_name = 'Playbook'
        ordering = ['-created_at']

    def __str__(self):
        return self.name


class TaskExecution(models.Model):
    """执行记录"""
    TASK_TYPE_CHOICES = (
        ('adhoc', 'Ad-Hoc'),
        ('playbook', 'Playbook'),
    )
    STATUS_CHOICES = (
        ('pending', '等待中'),
        ('running', '执行中'),
        ('success', '成功'),
        ('failed', '失败'),
    )
    task_type = models.CharField('任务类型', max_length=20, choices=TASK_TYPE_CHOICES)
    ansible_host = models.ForeignKey(
        AnsibleHost, on_delete=models.SET_NULL, null=True,
        verbose_name='Ansible节点', related_name='executions'
    )
    credential = models.ForeignKey(
        Credential, on_delete=models.SET_NULL, null=True,
        verbose_name='凭据', related_name='executions'
    )
    inventory = models.ForeignKey(
        Inventory, on_delete=models.SET_NULL, null=True,
        verbose_name='主机清单', related_name='executions'
    )
    playbook = models.ForeignKey(
        Playbook, on_delete=models.SET_NULL, null=True, blank=True,
        verbose_name='Playbook', related_name='executions'
    )
    module = models.CharField('模块', max_length=64, blank=True, default='')
    args = models.TextField('参数', blank=True, default='')
    extra_vars = models.TextField('额外变量', blank=True, default='')
    status = models.CharField('状态', max_length=20, choices=STATUS_CHOICES, default='pending')
    output = models.TextField('输出', blank=True, default='')
    started_at = models.DateTimeField('开始时间', null=True, blank=True)
    finished_at = models.DateTimeField('结束时间', null=True, blank=True)
    created_at = models.DateTimeField('创建时间', auto_now_add=True)

    class Meta:
        db_table = 'ansible_task_execution'
        verbose_name = '执行记录'
        ordering = ['-created_at']

    def __str__(self):
        return f'{self.get_task_type_display()} - {self.status}'
