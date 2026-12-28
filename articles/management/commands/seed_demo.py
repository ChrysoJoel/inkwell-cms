"""Create sample articles without exposing shared write credentials."""

import os

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils import timezone

from articles.models import Article, ArticleEvent, Category

SAMPLES = [
    (
        "Technology",
        "Designing a reliable web application",
        "A practical introduction to separating presentation, business logic and persistence.",
        "Reliable web applications begin with clear responsibilities. A request should travel through a predictable sequence: validate input, authorize the actor, perform the business operation and return a useful response.\n\nA relational database adds constraints that help keep data consistent. Automated tests should cover both the expected behavior and the failure cases.\n\nStart simple. Introduce complexity only when the application has a measurable need.",
    ),
    (
        "Engineering",
        "Why database constraints matter",
        "Protecting data integrity beyond application-level validation.",
        "Application validation provides helpful feedback, but database constraints remain essential. Unique constraints prevent duplicate values, while foreign keys protect relationships.\n\nTransactions group related changes so they succeed or fail together. In a publishing workflow, updating an article and recording its activity belong in the same transaction.",
    ),
    (
        "Product",
        "A better editorial workflow",
        "How drafts, reviews and archives help teams publish confidently.",
        "Every article starts as a draft. Writers prepare content and editors decide when it is ready for the public.\n\nArchiving removes outdated content from the public journal without discarding its history. Restoring an archived article returns it to draft so it can be reviewed again.",
    ),
    (
        "Engineering",
        "Testing access control",
        "Why a hidden button is not an authorization mechanism.",
        "The user interface can make permissions easier to understand, but it is not a security boundary. A server must independently check every protected operation.\n\nTest that users can do their own work, cannot modify another author’s drafts and cannot change publication status without the correct role.",
    ),
    (
        "Technology",
        "Deploying with environment variables",
        "Keep credentials and configuration outside the source code.",
        "Configuration varies between local development and production. A deployment should read the database connection string, secret key and trusted hostnames from the environment.\n\nKeep sensitive values out of Git. Use a managed database and configure HTTPS on the public service.",
    ),
    (
        "Product",
        "Writing for clarity",
        "Small editorial habits that improve the reader experience.",
        "A useful article begins with a clear purpose. Use an accurate title and a short summary to tell readers what they will learn.\n\nBreak long passages into paragraphs and avoid unnecessary jargon. Review the article before publishing and archive material that is no longer relevant.",
    ),
    (
        "Engineering",
        "The search bug hiding on page two",
        "A missing query string turned a narrow reading list back into the entire archive. Here’s how to catch it.",
        "The report came from a copy editor looking for a story about bridges. Six results looked right. The next page opened with a restaurant review.\n\nThe database had done exactly what we asked. Our Next link sent only the page number, dropping both the search term and the city desk filter. We copied the query parameters, removed the old page number and encoded the remaining values before building the link.\n\nThe regression test needed seven matching stories and an unrelated one. With six stories per page, the second page should contain exactly one result. That last assertion caught a second bug in the category selector before it reached the desk.",
    ),
]


class Command(BaseCommand):
    help = "Seed example content; optionally create private demo staff accounts from environment variables."

    @transaction.atomic
    def handle(self, *args, **options):
        User = get_user_model()
        writer, created = User.objects.get_or_create(
            username="inkwell-sample-writer",
            defaults={
                "first_name": "Inkwell",
                "last_name": "Editorial",
                "is_active": False,
            },
        )
        if created:
            writer.set_unusable_password()
            writer.save(update_fields=["password"])
        elif writer.is_active or writer.has_usable_password():
            raise CommandError(
                "Sample writer username already belongs to an active or password-enabled account."
            )
        for index, (topic, title, summary, body) in enumerate(SAMPLES, 1):
            if Article.objects.filter(slug=f"demo-article-{index}").exists():
                continue
            category = Category.objects.filter(slug=f"demo-{topic.lower()}").first()
            if not category:
                category, _ = Category.objects.get_or_create(
                    name=topic, defaults={"slug": f"demo-{topic.lower()}"}
                )
            article, created = Article.objects.get_or_create(
                slug=f"demo-article-{index}",
                defaults={
                    "title": title,
                    "summary": summary,
                    "body": body,
                    "category": category,
                    "author": writer,
                    "status": Article.Status.PUBLISHED,
                    "published_at": timezone.now(),
                },
            )
            if created:
                ArticleEvent.objects.create(article=article, action="seeded")
        category = Article.objects.get(slug="demo-article-2").category
        for status in (Article.Status.DRAFT, Article.Status.ARCHIVED):
            article, created = Article.objects.get_or_create(
                slug=f"demo-{status}",
                defaults={
                    "title": f"Example {status} article",
                    "summary": "Private example for the editorial dashboard.",
                    "body": "This example demonstrates the article lifecycle.",
                    "category": category,
                    "author": writer,
                    "status": status,
                    "published_at": timezone.now()
                    if status == Article.Status.ARCHIVED
                    else None,
                },
            )
            if created:
                ArticleEvent.objects.create(article=article, action="seeded")
        for group_name in ("Author", "Editor"):
            password = os.getenv(f"DEMO_{group_name.upper()}_PASSWORD")
            if not password:
                continue
            username = f"demo-{group_name.lower()}"
            if User.objects.filter(username=username).exists():
                self.stdout.write(f"{username} already exists; password unchanged.")
                continue
            user = User(username=username)
            try:
                validate_password(password, user)
            except ValidationError as error:
                raise CommandError("; ".join(error.messages))
            user.set_password(password)
            user.save()
            user.groups.add(Group.objects.get(name=group_name))
            self.stdout.write(f"Created private account {username}.")
        self.stdout.write(self.style.SUCCESS("Sample content ready."))
