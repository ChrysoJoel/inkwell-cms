from django.urls import path

from . import views

urlpatterns = [
    path("", views.home, name="home"),
    path("articles/<slug:slug>/", views.article_detail, name="article_detail"),
    path("workspace/", views.dashboard, name="dashboard"),
    path("workspace/articles/new/", views.article_create, name="article_create"),
    path("workspace/articles/<int:pk>/edit/", views.article_edit, name="article_edit"),
    path(
        "workspace/articles/<int:pk>/preview/",
        views.article_preview,
        name="article_preview",
    ),
    path(
        "workspace/articles/<int:pk>/status/<str:action>/",
        views.article_transition,
        name="article_transition",
    ),
    path("workspace/categories/", views.categories, name="categories"),
    path("workspace/categories/new/", views.category_form, name="category_create"),
    path(
        "workspace/categories/<int:pk>/edit/", views.category_form, name="category_edit"
    ),
    path(
        "workspace/categories/<int:pk>/delete/",
        views.category_delete,
        name="category_delete",
    ),
    path("healthz/", views.health, name="health"),
]
