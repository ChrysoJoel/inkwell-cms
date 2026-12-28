"""Central authorization rules. The server checks these on every write."""

from .models import Article


def role(user):
    if not user.is_authenticated or not user.is_active:
        return "Reader"
    if user.is_superuser and user.is_staff:
        return "Administrator"
    names = set(user.groups.values_list("name", flat=True))
    if "Editor" in names:
        return "Editor"
    if "Author" in names:
        return "Author"
    return "Reader"


def can_manage(user):
    return role(user) != "Reader"


def can_publish(user):
    return role(user) in ("Administrator", "Editor")


def can_edit(user, article):
    return can_publish(user) or (
        role(user) == "Author"
        and article.author_id == user.pk
        and article.status == Article.Status.DRAFT
    )


def can_preview(user, article):
    return can_publish(user) or (
        role(user) == "Author" and article.author_id == user.pk
    )
