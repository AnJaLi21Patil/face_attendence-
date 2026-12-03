from rest_framework import mixins, status, viewsets
from rest_framework.response import Response

from faces.engine import FaceError, single_face_embedding

from .models import Employee
from .serializers import EmployeeCreateSerializer, EmployeeSerializer


class EmployeeViewSet(mixins.ListModelMixin, mixins.DestroyModelMixin, viewsets.GenericViewSet):
    """Staff only. POST multipart: emp_id, name, department, photo (exactly one face)."""

    queryset = Employee.objects.filter(is_active=True)
    serializer_class = EmployeeSerializer

    def create(self, request):
        ser = EmployeeCreateSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        data = ser.validated_data

        existing = Employee.objects.filter(emp_id=data["emp_id"]).first()
        if existing and existing.is_active:
            return Response({"emp_id": ["This employee ID is already registered."]}, status=400)

        photo = request.FILES.get("photo")
        if photo is None:
            return Response({"photo": ["A photo is required."]}, status=400)
        try:
            embedding = single_face_embedding(photo.read())
        except FaceError as exc:
            return Response({"photo": [str(exc)]}, status=400)

        emp = existing or Employee(emp_id=data["emp_id"])  # re-registering a removed ID reactivates it
        emp.name, emp.department, emp.is_active = data["name"], data["department"], True
        emp.set_embedding(embedding)
        emp.save()
        return Response(EmployeeSerializer(emp).data, status=status.HTTP_201_CREATED)

    def perform_destroy(self, instance):
        instance.is_active = False
        instance.save(update_fields=["is_active"])
