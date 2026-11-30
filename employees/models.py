import numpy as np
from django.db import models


class Employee(models.Model):
    emp_id = models.CharField(max_length=32, unique=True)
    name = models.CharField(max_length=120)
    department = models.CharField(max_length=80, blank=True)
    embedding = models.BinaryField()  # float32 vector bytes; never exposed by the API
    is_active = models.BooleanField(default=True)  # soft delete keeps attendance history
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["emp_id"]

    def __str__(self):
        return f"{self.emp_id} - {self.name}"

    def set_embedding(self, vector):
        self.embedding = np.asarray(vector, dtype=np.float32).tobytes()

    def get_embedding(self):
        return np.frombuffer(bytes(self.embedding), dtype=np.float32)
