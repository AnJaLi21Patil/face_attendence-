"""Check-in / check-out rules. No camera, no model: fully unit-testable."""
from dataclasses import dataclass
from datetime import time

from django.conf import settings
from django.core.cache import cache
from django.db import transaction
from django.utils import timezone

from .models import AttendanceRecord


@dataclass
class MarkResult:
    action: str  # check_in | check_out | already_done | cooldown
    record: "AttendanceRecord | None"
    message: str


def office_start():
    hh, mm = settings.OFFICE_START_TIME.split(":")
    return time(int(hh), int(mm))


def mark(employee, now=None):
    now = timezone.localtime(now or timezone.now())

    # Cooldown: cache.add is atomic, so two simultaneous frames can't both pass.
    if not cache.add(f"att:cooldown:{employee.pk}", 1, settings.ATTENDANCE_COOLDOWN_SECONDS):
        return MarkResult("cooldown", None, f"{employee.name}, you were just processed.")

    with transaction.atomic():
        record, created = AttendanceRecord.objects.select_for_update().get_or_create(
            employee=employee,
            date=now.date(),
            defaults={
                "check_in": now,
                "status": (
                    AttendanceRecord.Status.LATE
                    if now.time() > office_start()
                    else AttendanceRecord.Status.PRESENT
                ),
            },
        )
        if created:
            return MarkResult("check_in", record, f"Checked in. Welcome, {employee.name}.")
        if record.check_out is None:
            record.check_out = now
            record.save(update_fields=["check_out"])
            return MarkResult("check_out", record, f"Checked out. See you, {employee.name}.")
    return MarkResult("already_done", record, f"{employee.name}, today's attendance is already complete.")
