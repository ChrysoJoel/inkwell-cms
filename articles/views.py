from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied, ValidationError
from django.core.paginator import Paginator
from django.db import DatabaseError, IntegrityError, connection
from django.db.models import Count, Q
from django.db.models.deletion import ProtectedError
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import (
    require_http_methods,
    require_POST,
    require_safe,
)

from .forms import ArticleForm, CategoryForm
from .models import Article, Category
from .permissions import can_edit, can_manage, can_preview, can_publish
from .selectors import filter_articles, public_articles, workspace_articles
from .services import create_article, save_category, transition_article, update_article


def filters(request):
    return {
        "query": request.GET.get("q", "").replace("\x00", "").strip()[:200],
        "category": request.GET.get("category", "").replace("\x00", "")[:100],
        "status": request.GET.get("status", "")[:12],
    }


def page_context(request, qs, size):
    params = request.GET.copy()
    params.pop("page", None)
    return {
        "page_obj": Paginator(qs, size).get_page(request.GET.get("page")),
        "page_query": params.urlencode(),
    }


@require_safe
def home(request):
    selected = filters(request)
    selected["status"] = ""
    qs = filter_articles(public_articles(), **selected)
    return render(
        request,
        "articles/home.html",
        {
            **page_context(request, qs, 6),
            **selected,
            "categories": Category.objects.filter(
                pk__in=public_articles().values("category_id")
            ),
        },
    )


@require_safe
def article_detail(request, slug):
    article = get_object_or_404(public_articles(), slug=slug)
    return render(
        request, "articles/detail.html", {"article": article, "preview": False}
    )


@login_required
@require_safe
def dashboard(request):
    if not can_manage(request.user):
        return redirect("home")
    base = workspace_articles(request.user)
    counts = base.aggregate(
        total=Count("pk"),
        draft=Count("pk", filter=Q(status="draft")),
        published=Count("pk", filter=Q(status="published")),
        archived=Count("pk", filter=Q(status="archived")),
    )
    selected = filters(request)
    return render(
        request,
        "articles/dashboard.html",
        {
            **page_context(request, filter_articles(base, **selected), 8),
            **selected,
            "counts": counts,
            "categories": Category.objects.all(),
            "statuses": Article.Status.choices,
        },
    )


@login_required
@require_http_methods(["GET", "POST"])
def article_create(request):
    if not can_manage(request.user):
        raise PermissionDenied
    form = ArticleForm(request.POST if request.method == "POST" else None)
    if request.method == "POST" and form.is_valid():
        article = create_article(request.user, form)
        messages.success(request, "Draft created.")
        return redirect(
            "article_preview" if "preview" in request.POST else "article_edit",
            pk=article.pk,
        )
    return render(
        request, "articles/form.html", {"form": form, "heading": "New article"}
    )


@login_required
@require_http_methods(["GET", "POST"])
def article_edit(request, pk):
    article = get_object_or_404(Article, pk=pk)
    if not can_edit(request.user, article):
        raise PermissionDenied
    form = ArticleForm(
        request.POST if request.method == "POST" else None, instance=article
    )
    if request.method == "POST" and form.is_valid():
        try:
            update_article(request.user, pk, form.cleaned_data)
        except Article.DoesNotExist:
            from django.http import Http404

            raise Http404
        messages.success(request, "Article saved.")
        if "preview" in request.POST:
            return redirect("article_preview", pk=pk)
        return redirect("dashboard")
    return render(
        request,
        "articles/form.html",
        {"form": form, "heading": "Edit article", "article": article},
    )


@login_required
@require_safe
def article_preview(request, pk):
    article = get_object_or_404(
        Article.objects.select_related("author", "category"), pk=pk
    )
    if not can_preview(request.user, article):
        raise PermissionDenied
    return render(
        request,
        "articles/detail.html",
        {
            "article": article,
            "preview": True,
            "editable": can_edit(request.user, article),
            **page_context(request, article.events.select_related("actor"), 20),
        },
    )


@login_required
@require_POST
def article_transition(request, pk, action):
    if not can_publish(request.user):
        raise PermissionDenied
    get_object_or_404(Article, pk=pk)
    try:
        transition_article(request.user, pk, action)
        messages.success(request, "Publication status updated.")
    except ValidationError as error:
        messages.error(request, error.messages[0])
    return redirect("dashboard")


@login_required
@require_safe
def categories(request):
    if not can_publish(request.user):
        raise PermissionDenied
    qs = Category.objects.annotate(article_count=Count("articles"))
    return render(request, "articles/categories.html", page_context(request, qs, 15))


@login_required
@require_http_methods(["GET", "POST"])
def category_form(request, pk=None):
    if not can_publish(request.user):
        raise PermissionDenied
    category = get_object_or_404(Category, pk=pk) if pk else None
    form = CategoryForm(
        request.POST if request.method == "POST" else None, instance=category
    )
    if request.method == "POST" and form.is_valid():
        try:
            save_category(request.user, form)
        except IntegrityError:
            form.add_error("name", "A category with this name already exists.")
        else:
            messages.success(request, "Category saved.")
            return redirect("categories")
    return render(
        request,
        "articles/form.html",
        {
            "form": form,
            "heading": "Edit category" if pk else "New category",
            "category_form": True,
        },
    )


@login_required
@require_POST
def category_delete(request, pk):
    if not can_publish(request.user):
        raise PermissionDenied
    category = get_object_or_404(Category, pk=pk)
    try:
        category.delete()
    except (ProtectedError, IntegrityError):
        messages.error(
            request, "Move all articles out of this category before deleting it."
        )
    else:
        messages.success(request, "Category deleted.")
    return redirect("categories")


@require_safe
def health(request):
    try:
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1")
            cursor.fetchone()
    except DatabaseError:
        return JsonResponse({"status": "unavailable"}, status=503)
    return JsonResponse({"status": "ok"})
