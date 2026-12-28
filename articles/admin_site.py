from django.contrib import admin


# Staff flags or individual model grants alone must never expose private drafts.
class EditorialAdminSite(admin.AdminSite):
    site_header = "Inkwell administration"

    def has_permission(self, request):
        return super().has_permission(request) and request.user.is_superuser
