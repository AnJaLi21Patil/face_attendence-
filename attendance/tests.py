from datetime import datetime
from unittest.mock import patch

import numpy as np
from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase
from django.utils import timezone
from rest_framework.test import APIClient

from attendance import service
from attendance.models import AttendanceRecord
from employees.models import Employee
from faces.engine import NoFaceError
from faces.matching import best_match


def at(h, m, day=16):
    return timezone.make_aware(datetime(2026, 11, day, h, m))


def make_emp(emp_id="E1", vec=None):
    e = Employee(emp_id=emp_id, name=f"Test {emp_id}", department="Eng")
    e.set_embedding(np.ones(4) if vec is None else vec)
    e.save()
    return e


def photo():
    return SimpleUploadedFile("a.jpg", b"fake", content_type="image/jpeg")


class ServiceTests(TestCase):
    def setUp(self):
        cache.clear()
        self.emp = make_emp()

    def test_check_in_then_out_then_done(self):
        r1 = service.mark(self.emp, at(8, 30))
        self.assertEqual(r1.action, "check_in")
        self.assertEqual(r1.record.status, "present")
        cache.clear()
        self.assertEqual(service.mark(self.emp, at(17, 0)).action, "check_out")
        cache.clear()
        self.assertEqual(service.mark(self.emp, at(17, 5)).action, "already_done")
        self.assertEqual(AttendanceRecord.objects.count(), 1)

    def test_late_after_office_start(self):
        self.assertEqual(service.mark(self.emp, at(9, 15)).record.status, "late")

    def test_exactly_on_start_is_not_late(self):
        self.assertEqual(service.mark(self.emp, at(9, 0)).record.status, "present")

    def test_cooldown_blocks_second_frame(self):
        service.mark(self.emp, at(8, 30))
        self.assertEqual(service.mark(self.emp, at(8, 30)).action, "cooldown")
        self.assertEqual(AttendanceRecord.objects.get().check_out, None)


class MatchingTests(TestCase):
    def test_match_and_reject(self):
        a, b = np.array([1, 0, 0]), np.array([0, 1, 0])
        item, score = best_match(np.array([0.9, 0.1, 0]), [("a", a), ("b", b)], 0.45)
        self.assertEqual(item, "a")
        self.assertGreater(score, 0.9)
        item, _ = best_match(np.array([0, 0, 1]), [("a", a), ("b", b)], 0.45)
        self.assertIsNone(item)
        self.assertEqual(best_match(a, [], 0.45), (None, 0.0))


class ApiTests(TestCase):
    def setUp(self):
        cache.clear()
        self.client = APIClient()
        self.staff = get_user_model().objects.create_user("admin", password="x", is_staff=True)

    @patch("employees.views.single_face_embedding", return_value=np.ones(512) / 22.6)
    def test_register_requires_staff_and_blocks_duplicates(self, _):
        body = {"emp_id": "E9", "name": "Asha", "department": "Eng", "photo": photo()}
        self.assertEqual(self.client.post("/api/employees/", body, format="multipart").status_code, 403)
        self.client.force_authenticate(self.staff)
        r = self.client.post("/api/employees/", body, format="multipart")
        self.assertEqual(r.status_code, 201)
        self.assertNotIn("embedding", r.json())
        body["photo"] = photo()
        self.assertEqual(self.client.post("/api/employees/", body, format="multipart").status_code, 400)

    @patch("employees.views.single_face_embedding", side_effect=NoFaceError("No face detected."))
    def test_register_rejects_bad_photo(self, _):
        self.client.force_authenticate(self.staff)
        r = self.client.post("/api/employees/", {"emp_id": "E1", "name": "A", "photo": photo()}, format="multipart")
        self.assertEqual(r.status_code, 400)
        self.assertFalse(Employee.objects.exists())

    def test_soft_delete_keeps_history(self):
        emp = make_emp()
        service.mark(emp, at(8, 0))
        self.client.force_authenticate(self.staff)
        self.assertEqual(self.client.delete(f"/api/employees/{emp.pk}/").status_code, 204)
        emp.refresh_from_db()
        self.assertFalse(emp.is_active)
        self.assertEqual(AttendanceRecord.objects.count(), 1)

    def test_mark_endpoint_outcomes(self):
        emp = make_emp()
        with patch("attendance.views.identify", return_value=(emp, 0.9)):
            r = self.client.post("/api/attendance/mark/", {"image": photo()}, format="multipart")
            self.assertEqual((r.status_code, r.json()["action"]), (200, "check_in"))
        with patch("attendance.views.identify", return_value=(None, 0.1)):
            r = self.client.post("/api/attendance/mark/", {"image": photo()}, format="multipart")
            self.assertEqual((r.status_code, r.json()["status"]), (404, "unknown"))
        with patch("attendance.views.identify", side_effect=NoFaceError("No face detected.")):
            r = self.client.post("/api/attendance/mark/", {"image": photo()}, format="multipart")
            self.assertEqual(r.status_code, 422)
        self.assertEqual(self.client.post("/api/attendance/mark/", {}, format="multipart").status_code, 400)

    def test_reports_and_dashboard_are_staff_only(self):
        self.assertEqual(self.client.get("/api/attendance/").status_code, 403)
        self.assertEqual(self.client.get("/api/dashboard/").status_code, 403)
        emp = make_emp()
        make_emp("E2")
        service.mark(emp, timezone.now())
        self.client.force_authenticate(self.staff)
        d = self.client.get("/api/dashboard/").json()
        self.assertEqual((d["total"], d["present"], d["absent"]), (2, 1, 1))
        self.assertEqual(len(self.client.get("/api/attendance/").json()), 1)
        csv_resp = self.client.get("/api/attendance/export/")
        self.assertEqual(csv_resp["Content-Type"], "text/csv")
        self.assertEqual(self.client.get("/api/attendance/?date=bad").status_code, 400)
