from django.contrib.admin.apps import AdminConfig
from django.apps import AppConfig


class ArticlesConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "articles"


class EditorialAdminConfig(AdminConfig):
    default_site = "articles.admin_site.EditorialAdminSite"
