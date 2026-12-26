
from django.db import models
from django.conf import settings
from categories.models import Category


class Complaint(models.Model):

    class Status(models.TextChoices):
        SUBMITTED = 'SUBMITTED', 'Submitted'
        UNDER_REVIEW = 'UNDER_REVIEW', 'Under Review'
        ASSIGNED = 'ASSIGNED', 'Assigned'
        IN_PROGRESS = 'IN_PROGRESS', 'In Progress'
        RESOLVED = 'RESOLVED', 'Resolved'
        CLOSED = 'CLOSED', 'Closed'
        REJECTED = 'REJECTED', 'Rejected'

    class Priority(models.TextChoices):
        LOW = 'LOW', 'Low'
        MEDIUM = 'MEDIUM', 'Medium'
        HIGH = 'HIGH', 'High'
        CRITICAL = 'CRITICAL', 'Critical'

    complaint_number = models.CharField(
        max_length=30,
        unique=True
    )

    title = models.CharField(max_length=200)

    description = models.TextField()

    location = models.CharField(max_length=255)

    latitude = models.DecimalField(
        max_digits=9,
        decimal_places=6,
        null=True,
        blank=True
    )

    longitude = models.DecimalField(
        max_digits=9,
        decimal_places=6,
        null=True,
        blank=True
    )

    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.SUBMITTED
    )

    priority = models.CharField(
        max_length=20,
        choices=Priority.choices,
        default=Priority.MEDIUM
    )

    citizen = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name='complaints'
    )

    category = models.ForeignKey(
        Category,
        on_delete=models.PROTECT,
        related_name='complaints'
    )

    assigned_to = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='assigned_complaints'
    )

    created_at = models.DateTimeField(auto_now_add=True)

    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        indexes = [
            models.Index(fields=['status']),
            models.Index(fields=['priority']),
            models.Index(fields=['created_at']),
        ]
        constraints = [
            models.CheckConstraint(
                condition=(
                    models.Q(latitude__gte=-90) &
                    models.Q(latitude__lte=90) |
                    models.Q(latitude__isnull=True)
                ),
                name='valid_complaint_latitude'
            ),
            models.CheckConstraint(
                condition=(
                    models.Q(longitude__gte=-180) &
                    models.Q(longitude__lte=180) |
                    models.Q(longitude__isnull=True)
                ),
                name='valid_complaint_longitude'
            ),
        ]

    def __str__(self):
        return self.complaint_number


class ComplaintImage(models.Model):

    class ImageType(models.TextChoices):
        BEFORE = 'BEFORE', 'Before'
        AFTER = 'AFTER', 'After'

    complaint = models.ForeignKey(
        Complaint,
        on_delete=models.CASCADE,
        related_name='images'
    )

    image = models.ImageField(upload_to='complaints/')

    image_type = models.CharField(
        max_length=10,
        choices=ImageType.choices,
        default=ImageType.BEFORE
    )

    uploaded_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.complaint.complaint_number} - {self.image_type}"


class ComplaintStatusHistory(models.Model):

    complaint = models.ForeignKey(
        Complaint,
        on_delete=models.CASCADE,
        related_name='status_history'
    )

    old_status = models.CharField(
        max_length=20,
        choices=Complaint.Status.choices,
        null=True,
        blank=True
    )

    new_status = models.CharField(
        max_length=20,
        choices=Complaint.Status.choices
    )

    changed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        related_name='status_changes'
    )

    remarks = models.TextField(blank=True)

    changed_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.complaint.complaint_number} - {self.new_status}"


class Assignment(models.Model):

    complaint = models.ForeignKey(
        Complaint,
        on_delete=models.CASCADE,
        related_name='assignments'
    )

    worker = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name='work_assignments'
    )

    assigned_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name='created_assignments'
    )

    assigned_at = models.DateTimeField(auto_now_add=True)

    is_current = models.BooleanField(default=True)

    class Meta:
        indexes = [
            models.Index(fields=['complaint', 'is_current']),
            models.Index(fields=['worker', 'is_current']),
        ]

    def __str__(self):
        return f"{self.complaint.complaint_number} - {self.worker.username}"


class Feedback(models.Model):

    complaint = models.OneToOneField(
        Complaint,
        on_delete=models.CASCADE,
        related_name='feedback'
    )

    citizen = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='feedbacks'
    )

    rating = models.PositiveSmallIntegerField()

    comment = models.TextField(blank=True)

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=(
                    models.Q(rating__gte=1) &
                    models.Q(rating__lte=5)
                ),
                name='valid_feedback_rating'
            )
        ]

    def __str__(self):
        return f"{self.complaint.complaint_number} - {self.rating}/5"
