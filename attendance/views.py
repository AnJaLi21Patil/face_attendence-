import csv
from collections import defaultdict

from django.http import HttpResponse
from django.utils import timezone
from django.utils.dateparse import parse_date
from rest_framework.exceptions import ValidationError
from rest_framework.parsers import MultiPartParser
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView

from employees.models import Employee
from faces.engine import FaceError
from faces.recognizer import identify

from . import service
from .models import AttendanceRecord


def _iso(dt):
    return timezone.localtime(dt).isoformat() if dt else None


def _row(r):
    e = r.employee
    return {
        "emp_id": e.emp_id,
        "name": e.name,
        "department": e.department,
        "date": r.date.isoformat(),
        "check_in": _iso(r.check_in),
        "check_out": _iso(r.check_out),
        "status": r.status,
    }


def _date_param(request, name, default):
    raw = request.query_params.get(name)
    if not raw:
        return default
    value = parse_date(raw)
    if value is None:
        raise ValidationError({name: ["Use YYYY-MM-DD."]})
    return value


def _filtered(request):
    today = timezone.localdate()
    start = _date_param(request, "date_from", _date_param(request, "date", today))
    end = _date_param(request, "date_to", start)
    qs = AttendanceRecord.objects.select_related("employee").filter(date__gte=start, date__lte=end)
    if dept := request.query_params.get("department"):
        qs = qs.filter(employee__department=dept)
    if emp := request.query_params.get("emp_id"):
        qs = qs.filter(employee__emp_id=emp)
    return qs


class MarkAttendanceView(APIView):
    """Public kiosk endpoint. POST multipart: image. Throttled per IP."""

    authentication_classes = []  # no session, so no CSRF needed for the kiosk
    permission_classes = [AllowAny]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "mark"
    parser_classes = [MultiPartParser]

    def post(self, request):
        image = request.FILES.get("image")
        if image is None:
            return Response({"status": "error", "message": "No image received."}, status=400)
        try:
            employee, score = identify(image.read())
        except FaceError as exc:
            return Response({"status": "error", "message": str(exc)}, status=422)
        if employee is None:
            return Response(
                {"status": "unknown", "message": "Face not recognised. No attendance recorded."},
                status=404,
            )
        result = service.mark(employee)
        return Response(
            {
                "status": "ok",
                "action": result.action,
                "message": result.message,
                "employee": {"emp_id": employee.emp_id, "name": employee.name, "department": employee.department},
                "record": _row(result.record) if result.record else None,
            }
        )


class AttendanceListView(APIView):
    """Staff. ?date= or ?date_from=&date_to= ; optional department, emp_id."""

    def get(self, request):
        return Response([_row(r) for r in _filtered(request)])


class AttendanceExportView(APIView):
    def get(self, request):
        resp = HttpResponse(content_type="text/csv")
        resp["Content-Disposition"] = 'attachment; filename="attendance.csv"'
        w = csv.writer(resp)
        w.writerow(["Employee ID", "Name", "Department", "Date", "Check in", "Check out", "Status"])
        for r in _filtered(request):
            row = _row(r)
            w.writerow([row["emp_id"], row["name"], row["department"], row["date"],
                        row["check_in"] or "", row["check_out"] or "", row["status"]])
        return resp


class DashboardView(APIView):
    """Staff. Summary for ?date= (default today)."""

    def get(self, request):
        day = _date_param(request, "date", timezone.localdate())
        employees = list(Employee.objects.filter(is_active=True))
        records = list(AttendanceRecord.objects.filter(date=day, employee__is_active=True).select_related("employee"))

        total_by_dept = defaultdict(int)
        for e in employees:
            total_by_dept[e.department or "Unassigned"] += 1
        present_by_dept = defaultdict(int)
        for r in records:
            present_by_dept[r.employee.department or "Unassigned"] += 1

        return Response(
            {
                "date": day.isoformat(),
                "total": len(employees),
                "present": len(records),
                "late": sum(1 for r in records if r.status == AttendanceRecord.Status.LATE),
                "checked_out": sum(1 for r in records if r.check_out),
                "absent": max(len(employees) - len(records), 0),
                "departments": [
                    {"department": d, "present": present_by_dept[d], "total": t}
                    for d, t in sorted(total_by_dept.items())
                ],
            }
        )
