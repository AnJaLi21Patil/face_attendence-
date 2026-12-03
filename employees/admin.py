from django.contrib import admin

from .models import Employee


@admin.register(Employee)
class EmployeeAdmin(admin.ModelAdmin):
    list_display = ["emp_id", "name", "department", "is_active", "created_at"]
    list_filter = ["department", "is_active"]
    search_fields = ["emp_id", "name"]
    exclude = ["embedding"]

    def has_add_permission(self, request):
        return False  # employees need a face photo, so register them from the Employees page
