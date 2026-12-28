"""Transactional business operations and publication state transitions."""

from uuid import uuid4

from django.core.exceptions import PermissionDenied, ValidationError
from django.db import transaction
from django.utils import timezone
from django.utils.text import slugify

from .models import Article, ArticleEvent
from .permissions import can_edit, can_manage, can_publish

TRANSITIONS = {
    Article.Status.DRAFT: {"publish": Article.Status.PUBLISHED},
    Article.Status.PUBLISHED: {"archive": Article.Status.ARCHIVED},
    Article.Status.ARCHIVED: {"restore": Article.Status.DRAFT},
}


def new_slug(text, limit):
    # Random suffix avoids collisions even under concurrent submissions.
    suffix = uuid4().hex[:12]
    return f"{slugify(text)[: limit - 13] or 'item'}-{suffix}"


@transaction.atomic
def create_article(user, form):
    if not can_manage(user):
        raise PermissionDenied
    article = form.save(commit=False)
    article.author = user
    article.slug = new_slug(article.title, 200)
    article.status = Article.Status.DRAFT
    article.save()
    ArticleEvent.objects.create(article=article, actor=user, action="created")
    return article


@transaction.atomic
def update_article(user, pk, cleaned_data):
    article = Article.objects.select_for_update().get(pk=pk)
    if not can_edit(user, article):
        raise PermissionDenied
    for field in ("title", "summary", "body", "category"):
        setattr(article, field, cleaned_data[field])
    article.save()
    ArticleEvent.objects.create(article=article, actor=user, action="edited")
    return article


@transaction.atomic
def transition_article(user, pk, action):
    if not can_publish(user):
        raise PermissionDenied
    article = Article.objects.select_for_update().get(pk=pk)
    target = TRANSITIONS.get(article.status, {}).get(action)
    if target is None:
        raise ValidationError(
            "This action is not available for the current article status."
        )
    article.status = target
    if target == Article.Status.PUBLISHED:
        article.published_at = timezone.now()
    elif target == Article.Status.DRAFT:
        article.published_at = None
    article.save(update_fields=["status", "published_at", "updated_at"])
    ArticleEvent.objects.create(article=article, actor=user, action=action)
    return article


@transaction.atomic
def save_category(user, form):
    if not can_publish(user):
        raise PermissionDenied
    category = form.save(commit=False)
    if not category.pk:
        category.slug = new_slug(category.name, 100)
    category.save()
    return category
