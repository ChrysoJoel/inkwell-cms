from .permissions import role


def access(request):
    current = role(request.user)
    return {
        "current_role": current,
        "may_manage": current != "Reader",
        "may_publish": current in ("Administrator", "Editor"),
    }
