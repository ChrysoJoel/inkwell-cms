from django.contrib import admin

from .models import Article, ArticleEvent, Category


# The editorial workspace is the only write path for articles, preserving the audit log.
class ReadOnlyAdmin(admin.ModelAdmin):
    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(Article)
class ArticleAdmin(ReadOnlyAdmin):
    list_display = ("title", "status", "category", "author", "updated_at")
    list_filter = ("status", "category")
    search_fields = ("title", "summary", "body")


@admin.register(ArticleEvent)
class ArticleEventAdmin(ReadOnlyAdmin):
    list_display = ("article", "actor", "action", "created_at")
    list_filter = ("action",)


@admin.register(Category)
class CategoryAdmin(ReadOnlyAdmin):
    list_display = ("name", "slug")
