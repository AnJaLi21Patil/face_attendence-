from django.contrib import admin
from django.contrib.admin.views.decorators import staff_member_required
from django.urls import include, path
from django.views.generic import TemplateView

urlpatterns = [
    path("admin/", admin.site.urls),
    # Kiosk page: public. Management pages: staff login required.
    path("", TemplateView.as_view(template_name="mark.html"), name="mark"),
    path("register/", staff_member_required(TemplateView.as_view(template_name="register.html")), name="register"),
    path("dashboard/", staff_member_required(TemplateView.as_view(template_name="dashboard.html")), name="dashboard"),
    path("api/", include("employees.urls")),
    path("api/", include("attendance.urls")),
]
