from rest_framework import serializers

from .models import Employee


class EmployeeSerializer(serializers.ModelSerializer):
    class Meta:
        model = Employee
        fields = ["id", "emp_id", "name", "department", "created_at"]


class EmployeeCreateSerializer(serializers.Serializer):
    emp_id = serializers.CharField(max_length=32)
    name = serializers.CharField(max_length=120)
    department = serializers.CharField(max_length=80, required=False, allow_blank=True, default="")
