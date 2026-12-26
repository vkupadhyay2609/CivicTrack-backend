
from django.db import models

from departments.models import Department


class Category(models.Model):

    name = models.CharField(max_length=100)

    description = models.TextField(blank=True)

    department = models.ForeignKey(
        Department,
        on_delete=models.PROTECT,
        related_name='categories'
    )

    is_active = models.BooleanField(default=True)

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=['name', 'department'],
                name='unique_category_per_department'
            )
        ]

    def __str__(self):
        return self.name
