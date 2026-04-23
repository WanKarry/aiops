from django.contrib.auth.models import AbstractUser
from django.db import models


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
    created_at = models.DateTimeField('创建时间', auto_now_add=True)
    updated_at = models.DateTimeField('更新时间', auto_now=True)

    class Meta:
        db_table = 'user'
        verbose_name = '用户'
        verbose_name_plural = verbose_name
        ordering = ['-created_at']

    def __str__(self):
        return self.username
