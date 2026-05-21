from django.apps import AppConfig


class DbMgmtConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'apps.db_mgmt'
    verbose_name = '数据库管理'
