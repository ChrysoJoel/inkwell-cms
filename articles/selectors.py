"""Read queries are kept separate from HTTP views and write operations."""

from django.db.models import Q
from django.utils import timezone

from .models import Article
from .permissions import can_publish


def public_articles():
    return (
        Article.objects.filter(
            status=Article.Status.PUBLISHED, published_at__lte=timezone.now()
        )
        .select_related("category", "author")
        .order_by("-published_at", "-pk")
    )


def workspace_articles(user):
    qs = Article.objects.select_related("category", "author")
    return qs if can_publish(user) else qs.filter(author=user)


def filter_articles(qs, query="", category="", status=""):
    if query:
        qs = qs.filter(
            Q(title__icontains=query)
            | Q(summary__icontains=query)
            | Q(body__icontains=query)
        )
    if category:
        qs = qs.filter(category__slug=category)
    if status in Article.Status.values:
        qs = qs.filter(status=status)
    return qs
