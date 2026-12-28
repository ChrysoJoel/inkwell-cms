"""Shared login budget for both Django sign-in forms."""

from datetime import timedelta
from unicodedata import normalize

from django.db import transaction
from django.http import HttpResponse
from django.utils import timezone
from django.utils.cache import add_never_cache_headers
from django.utils.crypto import salted_hmac
from django.utils.deprecation import MiddlewareMixin

from .models import LoginWindow


@transaction.atomic
def reserve_attempt(username):
    now = timezone.now()
    # Match Django's username normalization. No raw login identifiers in the table.
    key = salted_hmac(
        "inkwell.login",
        normalize("NFKC", username.strip()).casefold(),
        algorithm="sha256",
    ).hexdigest()
    LoginWindow.objects.filter(expires__lte=now).delete()
    window, _ = LoginWindow.objects.select_for_update().get_or_create(
        key=key, defaults={"expires": now + timedelta(minutes=5)}
    )
    if window.attempts >= 8:
        return int((window.expires - now).total_seconds()) + 1
    window.attempts += 1
    window.save(update_fields=["attempts"])
    return 0


class AccessMiddleware(MiddlewareMixin):
    def process_view(self, request, view_func, view_args, view_kwargs):
        if request.method == "POST" and request.resolver_match.view_name in {
            "login",
            "admin:login",
        }:
            retry = reserve_attempt(request.POST.get("username", ""))
            if retry:
                return HttpResponse(
                    f"Too many sign-in attempts. Try again in {retry} seconds.",
                    status=429,
                    headers={"Retry-After": str(retry)},
                )

    def process_response(self, request, response):
        if request.path_info.startswith(("/workspace/", "/admin/", "/accounts/")):
            add_never_cache_headers(response)
        return response
