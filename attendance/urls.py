from django.urls import path

from . import views

urlpatterns = [
    path("attendance/mark/", views.MarkAttendanceView.as_view(), name="attendance-mark"),
    path("attendance/export/", views.AttendanceExportView.as_view(), name="attendance-export"),
    path("attendance/", views.AttendanceListView.as_view(), name="attendance-list"),
    path("dashboard/", views.DashboardView.as_view(), name="dashboard-data"),
]
