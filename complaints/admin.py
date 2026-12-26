from django.contrib import admin
from .models import (
    Complaint,
    ComplaintImage,
    ComplaintStatusHistory,
    Assignment,
    Feedback
)

admin.site.register(Complaint)
admin.site.register(ComplaintImage)
admin.site.register(ComplaintStatusHistory)
admin.site.register(Assignment)
admin.site.register(Feedback)