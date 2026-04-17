from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin

from .forms import UserChangeForm, UserCreationForm
from .models import MasterProfile, User


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    add_form = UserCreationForm
    form = UserChangeForm
    ordering = ("email",)
    list_display = ("email", "role", "is_staff", "is_active", "created_at")
    list_filter = ("role", "is_active", "is_staff")
    search_fields = ("email",)
    readonly_fields = ("created_at", "updated_at", "last_login")
    fieldsets = (
        (None, {"fields": ("email", "password")}),
        ("Permissions", {"fields": ("role", "is_staff", "is_superuser", "is_active", "groups", "user_permissions")}),
        ("Dates", {"fields": ("last_login", "created_at", "updated_at")}),
    )
    add_fieldsets = (
        (
            None,
            {
                "classes": ("wide",),
                "fields": ("email", "password1", "password2", "role", "is_staff", "is_superuser"),
            },
        ),
    )

    def has_module_permission(self, request):
        return request.user.is_authenticated and request.user.is_super_admin

    def has_view_permission(self, request, obj=None):
        return request.user.is_authenticated and request.user.is_super_admin

    def has_add_permission(self, request):
        return request.user.is_authenticated and request.user.is_super_admin

    def has_change_permission(self, request, obj=None):
        return request.user.is_authenticated and request.user.is_super_admin

    def has_delete_permission(self, request, obj=None):
        return request.user.is_authenticated and request.user.is_super_admin


@admin.register(MasterProfile)
class MasterProfileAdmin(admin.ModelAdmin):
    list_display = ("master_id", "full_name", "phone_number", "telegram_user_id", "is_active", "created_at")
    list_filter = ("is_active", "created_at")
    search_fields = ("master_id", "first_name", "last_name", "phone_number", "telegram_username")
    readonly_fields = ("master_id", "telegram_user_id", "telegram_username", "created_at", "updated_at")
