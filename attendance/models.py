from django.db import models

from employees.models import Employee


class AttendanceRecord(models.Model):
    class Status(models.TextChoices):
        PRESENT = "present", "Present"
        LATE = "late", "Late"

    employee = models.ForeignKey(Employee, on_delete=models.PROTECT, related_name="records")
    date = models.DateField()
    check_in = models.DateTimeField(null=True, blank=True)
    check_out = models.DateTimeField(null=True, blank=True)
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.PRESENT)

    class Meta:
        ordering = ["-date", "-check_in"]
        constraints = [
            models.UniqueConstraint(fields=["employee", "date"], name="uniq_employee_date"),
        ]

    def __str__(self):
        return f"{self.employee.emp_id} {self.date}"
