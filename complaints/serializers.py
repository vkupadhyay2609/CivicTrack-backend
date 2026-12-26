
from rest_framework import serializers
from django.utils import timezone

from .models import (
    Complaint,
    ComplaintStatusHistory,
    Assignment,
    ComplaintImage,
    Feedback
)


# ------------------------------------------
# COMPLAINT IMAGE SERIALIZER
# ------------------------------------------

class ComplaintImageSerializer(serializers.ModelSerializer):

    class Meta:
        model = ComplaintImage

        fields = [
            'id',
            'complaint',
            'image',
            'image_type',
            'uploaded_at'
        ]

        read_only_fields = [
            'id',
            'uploaded_at'
        ]


# ------------------------------------------
# COMPLAINT SERIALIZER
# ------------------------------------------

class ComplaintSerializer(serializers.ModelSerializer):

    images = ComplaintImageSerializer(many=True, read_only=True)

    feedback = serializers.SerializerMethodField()

    citizen_username = serializers.CharField(
        source='citizen.username',
        read_only=True
    )

    category_name = serializers.CharField(
        source='category.name',
        read_only=True
    )

    department_name = serializers.CharField(
    source='category.department.name',
    read_only=True
    )

    assigned_to_username = serializers.CharField(
        source='assigned_to.username',
        read_only=True,
        allow_null=True
    )

    def get_feedback(self, obj):

        try:
            feedback = obj.feedback
        except Feedback.DoesNotExist:
            return None

        return FeedbackSerializer(feedback).data

    class Meta:
        model = Complaint

        fields = [
            'id',
            'complaint_number',
            'title',
            'description',
            'location',
            'latitude',
            'longitude',
            'status',
            'priority',
            'citizen',
            'category',
            'assigned_to',
            'created_at',
            'updated_at',
            'images',
            'feedback',
            'citizen_username',
            'category_name',
            'assigned_to_username',
            'department_name',
        ]

        read_only_fields = [
            'id',
            'complaint_number',
            'status',
            'citizen',
            'assigned_to',
            'created_at',
            'updated_at'
        ]

    def create(self, validated_data):

        year = timezone.now().year

        last_complaint = Complaint.objects.filter(
            complaint_number__startswith=f"CIV-{year}-"
        ).order_by('-id').first()

        if last_complaint:
            last_number = int(
                last_complaint.complaint_number.split('-')[-1]
            )
            new_number = last_number + 1
        else:
            new_number = 1

        complaint_number = f"CIV-{year}-{new_number:04d}"

        return Complaint.objects.create(
            complaint_number=complaint_number,
            **validated_data
        )


# ------------------------------------------
# COMPLAINT STATUS SERIALIZER
# ------------------------------------------

class ComplaintStatusSerializer(serializers.Serializer):

    status = serializers.ChoiceField(
        choices=Complaint.Status.choices
    )

    remarks = serializers.CharField(
        required=False,
        allow_blank=True
    )


# ------------------------------------------
# COMPLAINT PRIORITY SERIALIZER
# ------------------------------------------

class ComplaintPrioritySerializer(serializers.ModelSerializer):

    class Meta:
        model = Complaint

        fields = [
            'priority'
        ]


# ------------------------------------------
# COMPLAINT STATUS HISTORY SERIALIZER
# ------------------------------------------

class ComplaintStatusHistorySerializer(serializers.ModelSerializer):

    changed_by_username = serializers.CharField(
        source='changed_by.username',
        read_only=True
    )

    class Meta:
        model = ComplaintStatusHistory
        fields = '__all__'

        read_only_fields = [
            'id',
            'complaint',
            'old_status',
            'new_status',
            'changed_by',
            'changed_at'
        ]


# ------------------------------------------
# ASSIGNMENT SERIALIZER
# ------------------------------------------

class AssignmentSerializer(serializers.ModelSerializer):

    class Meta:
        model = Assignment

        fields = [
            'id',
            'complaint',
            'worker',
            'assigned_by',
            'assigned_at',
            'is_current'
        ]

        read_only_fields = [
            'id',
            'assigned_by',
            'assigned_at',
            'is_current'
        ]


# ------------------------------------------
# FEEDBACK SERIALIZER
# ------------------------------------------


class FeedbackSerializer(serializers.ModelSerializer):

    class Meta:
        model = Feedback

        fields = [
            'id',
            'complaint',
            'citizen',
            'rating',
            'comment',
            'created_at'
        ]

        read_only_fields = [
            'id',
            'complaint',
            'citizen',
            'created_at'
        ]
        
    def validate(self, attrs):

        request = self.context.get('request')
        complaint = attrs.get('complaint')

        if request and complaint:

            if complaint.citizen != request.user:
                raise serializers.ValidationError(
                    "You can only submit feedback for your own complaint."
                )

            if complaint.status not in [
                Complaint.Status.RESOLVED,
                Complaint.Status.CLOSED
            ]:
                raise serializers.ValidationError(
                    "Feedback can only be submitted after complaint resolution."
                )

        return attrs
