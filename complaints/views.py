
from django.db import transaction
from django.contrib.auth import get_user_model
from django.db.models import Q
from django.shortcuts import get_object_or_404

from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.pagination import PageNumberPagination

from .models import (
    Complaint,
    ComplaintStatusHistory,
    Assignment,
    ComplaintImage,
    Feedback
)

from .serializers import (
    ComplaintSerializer,
    ComplaintStatusSerializer,
    ComplaintStatusHistorySerializer,
    ComplaintPrioritySerializer,
    AssignmentSerializer,
    ComplaintImageSerializer,
    FeedbackSerializer
)

from notifications.models import Notification


User = get_user_model()


# ------------------------------------------
# TEST API
# ------------------------------------------

@api_view(['GET'])
@permission_classes([AllowAny])
def test_api(request):

    return Response({
        "message": "Welcome to the CivicTrack API!",
        "status": "success"
    })


# ------------------------------------------
# GET ALL COMPLAINTS
# ------------------------------------------

@api_view(['GET'])
def get_complaints(request):

    user = request.user

    if user.role == 'CITIZEN':
        complaints = Complaint.objects.filter(citizen=user)

    elif user.role == 'WORKER':
        complaints = Complaint.objects.filter(assigned_to=user)

    elif user.role == 'ADMIN':
        complaints = Complaint.objects.all()

    else:
        complaints = Complaint.objects.none()

    search = request.GET.get('search')

    if search:
        complaints = complaints.filter(
            Q(title__icontains=search) |
            Q(complaint_number__icontains=search)
        )

    complaint_status = request.GET.get('status')

    if complaint_status:
        complaints = complaints.filter(status=complaint_status)

    priority = request.GET.get('priority')

    if priority:
        complaints = complaints.filter(priority=priority)

    complaints = complaints.order_by('-created_at')

    paginator = PageNumberPagination()
    paginator.page_size = 5

    result_page = paginator.paginate_queryset(
        complaints,
        request
    )

    serializer = ComplaintSerializer(
        result_page,
        many=True
    )

    return paginator.get_paginated_response(serializer.data)


# ------------------------------------------
# GET SINGLE COMPLAINT
# ------------------------------------------

@api_view(['GET'])
def get_complaint(request, pk):

    user = request.user

    if user.role == 'CITIZEN':

        complaint = get_object_or_404(
            Complaint,
            id=pk,
            citizen=user
        )

    elif user.role == 'WORKER':

        complaint = get_object_or_404(
            Complaint,
            id=pk,
            assigned_to=user
        )

    elif user.role == 'ADMIN':

        complaint = get_object_or_404(
            Complaint,
            id=pk
        )

    else:

        return Response(
            {"error": "Permission denied"},
            status=403
        )

    serializer = ComplaintSerializer(complaint)

    return Response(serializer.data)


# ------------------------------------------
# CREATE COMPLAINT
# ------------------------------------------

@api_view(['POST'])
def create_complaint(request):

    if request.user.role != 'CITIZEN':

        return Response(
            {"error": "Only citizens can create complaints"},
            status=403
        )

    if 'priority' in request.data:

        return Response(
            {"error": "Priority is assigned by the administration"},
            status=400
        )

    serializer = ComplaintSerializer(data=request.data)

    if serializer.is_valid():

        complaint = serializer.save(
            citizen=request.user
        )

        return Response(
            ComplaintSerializer(complaint).data,
            status=201
        )

    return Response(
        serializer.errors,
        status=400
    )


# ------------------------------------------
# UPDATE COMPLAINT
# ------------------------------------------

@api_view(['PUT', 'PATCH'])
def update_complaint(request, pk):

    user = request.user

    if user.role not in ['CITIZEN', 'ADMIN']:

        return Response(
            {"error": "Permission denied"},
            status=403
        )

    if user.role == 'CITIZEN':

        complaint = get_object_or_404(
            Complaint,
            id=pk,
            citizen=user
        )

        if complaint.status != 'SUBMITTED':

            return Response(
                {
                    "error": "You can only edit complaints that are submitted"
                },
                status=400
            )

        if 'priority' in request.data:

            return Response(
                {"error": "Citizens cannot change complaint priority"},
                status=400
            )

    else:

        # Admins must use the dedicated priority endpoint.
        if 'priority' in request.data:

            return Response(
                {
                    "error": (
                        "Use the priority update endpoint "
                        "to change complaint priority"
                    )
                },
                status=400
            )

        complaint = get_object_or_404(
            Complaint,
            id=pk
        )

    protected_fields = [
        'id',
        'complaint_number',
        'citizen',
        'assigned_to',
        'status',
        'created_at',
        'updated_at'
    ]

    submitted_protected_fields = [
        field for field in protected_fields
        if field in request.data
    ]

    if submitted_protected_fields:

        return Response(
            {
                "error": "These fields cannot be updated through this API",
                "fields": submitted_protected_fields
            },
            status=400
        )

    serializer = ComplaintSerializer(
        complaint,
        data=request.data,
        partial=request.method == 'PATCH'
    )

    if serializer.is_valid():

        serializer.save()

        return Response(serializer.data)

    return Response(
        serializer.errors,
        status=400
    )


# ------------------------------------------
# DELETE COMPLAINT
# ------------------------------------------

@api_view(['DELETE'])
def delete_complaint(request, pk):

    if request.user.role != 'ADMIN':

        return Response(
            {"error": "Only admins can delete complaints"},
            status=403
        )

    complaint = get_object_or_404(
        Complaint,
        id=pk
    )

    complaint.delete()

    return Response(
        {"message": "Complaint deleted successfully"},
        status=200
    )


# ------------------------------------------
# UPDATE COMPLAINT STATUS
# ------------------------------------------

@api_view(['PATCH'])
def update_complaint_status(request, pk):

    user = request.user

    if user.role not in ['ADMIN', 'WORKER']:

        return Response(
            {"error": "You cannot update complaint status"},
            status=403
        )

    with transaction.atomic():

        if user.role == 'ADMIN':

            complaint = get_object_or_404(
                Complaint.objects.select_for_update(),
                id=pk
            )

        else:

            complaint = get_object_or_404(
                Complaint.objects.select_for_update(),
                id=pk,
                assigned_to=user
            )

        serializer = ComplaintStatusSerializer(
            data=request.data
        )

        if not serializer.is_valid():

            return Response(
                serializer.errors,
                status=400
            )

        new_status = serializer.validated_data['status']

        remarks = serializer.validated_data.get('remarks', '')

        old_status = complaint.status

        if new_status == old_status:

            return Response(
                {"message": "Complaint already has this status"},
                status=200
            )

        admin_transitions = {
            'SUBMITTED': ['UNDER_REVIEW'],
            'UNDER_REVIEW': ['REJECTED'],
            'RESOLVED': ['CLOSED'],
            'REJECTED': ['UNDER_REVIEW'],
        }

        worker_transitions = {
            'ASSIGNED': ['IN_PROGRESS'],
            'IN_PROGRESS': ['RESOLVED'],
        }

        if user.role == 'ADMIN':
            allowed_transitions = admin_transitions

        else:
            allowed_transitions = worker_transitions

        if new_status not in allowed_transitions.get(old_status, []):

            return Response(
                {
                    "error": (
                        f"Cannot change status from "
                        f"{old_status} to {new_status}"
                    )
                },
                status=400
            )

        complaint.status = new_status

        complaint.save(
            update_fields=['status', 'updated_at']
        )

        ComplaintStatusHistory.objects.create(
            complaint=complaint,
            old_status=old_status,
            new_status=new_status,
            changed_by=user,
            remarks=remarks
        )

    return Response({
        "message": "Complaint status updated successfully",
        "old_status": old_status,
        "new_status": new_status
    })


# ------------------------------------------
# UPDATE COMPLAINT PRIORITY
# ------------------------------------------

@api_view(['PATCH'])
def update_complaint_priority(request, pk):

    if request.user.role != 'ADMIN':

        return Response(
            {"error": "Only admins can update complaint priority"},
            status=403
        )

    with transaction.atomic():

        complaint = get_object_or_404(
            Complaint.objects.select_for_update(),
            id=pk
        )

        serializer = ComplaintPrioritySerializer(
            complaint,
            data=request.data,
            partial=True
        )

        if not serializer.is_valid():

            return Response(
                serializer.errors,
                status=400
            )

        new_priority = serializer.validated_data['priority']

        old_priority = complaint.priority

        if new_priority == old_priority:

            return Response(
                {"message": "Complaint already has this priority"},
                status=200
            )

        serializer.save()

        Notification.objects.create(
            user=complaint.citizen,
            complaint=complaint,
            message=(
                f"Priority of complaint {complaint.complaint_number} "
                f"has been changed from {old_priority} to {new_priority}"
            )
        )

    return Response({
        "message": "Complaint priority updated successfully",
        "old_priority": old_priority,
        "new_priority": new_priority
    })


# ------------------------------------------
# GET COMPLAINT STATUS HISTORY
# ------------------------------------------

@api_view(['GET'])
def get_complaint_history(request, pk):

    user = request.user

    if user.role == 'CITIZEN':

        complaint = get_object_or_404(
            Complaint,
            id=pk,
            citizen=user
        )

    elif user.role == 'WORKER':

        complaint = get_object_or_404(
            Complaint,
            id=pk,
            assigned_to=user
        )

    elif user.role == 'ADMIN':

        complaint = get_object_or_404(
            Complaint,
            id=pk
        )

    else:

        return Response(
            {"error": "Permission denied"},
            status=403
        )

    history = complaint.status_history.all().order_by('changed_at')

    serializer = ComplaintStatusHistorySerializer(
        history,
        many=True
    )

    return Response(serializer.data)


# ------------------------------------------
# ASSIGN COMPLAINT TO WORKER
# ------------------------------------------

@api_view(['POST'])
def assign_complaint(request):

    if request.user.role != 'ADMIN':

        return Response(
            {"error": "Only admins can assign complaints"},
            status=403
        )

    serializer = AssignmentSerializer(data=request.data)

    if not serializer.is_valid():

        return Response(
            serializer.errors,
            status=400
        )

    complaint_data = serializer.validated_data['complaint']
    worker_data = serializer.validated_data['worker']

    with transaction.atomic():

        complaint = get_object_or_404(
            Complaint.objects.select_for_update(),
            id=complaint_data.id
        )

        worker = get_object_or_404(
            User.objects.select_for_update(),
            id=worker_data.id
        )

        if worker.role != 'WORKER':

            return Response(
                {"error": "Selected user is not a worker"},
                status=400
            )

        if not worker.is_active:

            return Response(
                {"error": "Cannot assign complaints to an inactive worker"},
                status=400
            )

        if complaint.status not in [
            'SUBMITTED',
            'UNDER_REVIEW',
            'ASSIGNED'
        ]:

            return Response(
                {"error": "This complaint cannot be assigned in its current status"},
                status=400
            )

        old_status = complaint.status
        old_worker = complaint.assigned_to

        if old_worker == worker and complaint.status == 'ASSIGNED':

            return Response(
                {"message": "This complaint is already assigned to this worker"},
                status=200
            )

        Assignment.objects.filter(
            complaint=complaint,
            is_current=True
        ).update(is_current=False)

        Assignment.objects.create(
            complaint=complaint,
            worker=worker,
            assigned_by=request.user,
            is_current=True
        )

        complaint.assigned_to = worker
        complaint.status = 'ASSIGNED'

        complaint.save(
            update_fields=[
                'assigned_to',
                'status',
                'updated_at'
            ]
        )

        if old_status != 'ASSIGNED' or old_worker != worker:

            if old_status != 'ASSIGNED':

                remarks = f"Assigned to {worker.username}"

            else:

                previous_worker = (
                    old_worker.username
                    if old_worker
                    else "Unknown worker"
                )

                remarks = (
                    f"Reassigned from {previous_worker} "
                    f"to {worker.username}"
                )

            ComplaintStatusHistory.objects.create(
                complaint=complaint,
                old_status=old_status,
                new_status='ASSIGNED',
                changed_by=request.user,
                remarks=remarks
            )

        Notification.objects.create(
            user=worker,
            complaint=complaint,
            message=(
                f"You have been assigned complaint "
                f"{complaint.complaint_number}"
            )
        )

    return Response(
        {
            "message": "Complaint assigned successfully",
            "complaint": complaint.complaint_number,
            "worker": worker.username
        },
        status=201
    )


# ------------------------------------------
# WORKER DASHBOARD
# ------------------------------------------

@api_view(['GET'])
def worker_dashboard(request):

    if request.user.role != 'WORKER':

        return Response(
            {"error": "Only workers can access this dashboard"},
            status=403
        )

    complaints = Complaint.objects.filter(
        assigned_to=request.user
    ).order_by('-created_at')

    serializer = ComplaintSerializer(
        complaints,
        many=True
    )

    return Response(serializer.data)


# ------------------------------------------
# UPLOAD COMPLAINT IMAGE
# ------------------------------------------

@api_view(['POST'])
def upload_complaint_image(request):

    serializer = ComplaintImageSerializer(data=request.data)

    if not serializer.is_valid():

        return Response(
            serializer.errors,
            status=400
        )

    complaint = serializer.validated_data['complaint']
    image_type = serializer.validated_data['image_type']
    user = request.user

    if image_type == 'BEFORE':

        if user.role != 'CITIZEN' or complaint.citizen != user:

            return Response(
                {
                    "error": "You can only upload images for your own complaints"
                },
                status=403
            )

        if complaint.status not in ['SUBMITTED', 'UNDER_REVIEW']:

            return Response(
                {
                    "error": "Before images can only be uploaded before work starts"
                },
                status=400
            )

    elif image_type == 'AFTER':

        if user.role != 'WORKER':

            return Response(
                {"error": "Only workers can upload completion images"},
                status=403
            )

        if not user.is_active:

            return Response(
                {"error": "Inactive workers cannot upload images"},
                status=403
            )

        if complaint.assigned_to != user:

            return Response(
                {
                    "error": "Only the assigned worker can upload completion images"
                },
                status=403
            )

        if complaint.status != 'IN_PROGRESS':

            return Response(
                {
                    "error": "After images can only be uploaded while work is in progress"
                },
                status=400
            )

    image = serializer.save()

    return Response(
        {
            "message": "Image uploaded successfully",
            "data": ComplaintImageSerializer(
                image,
                context={'request': request}
            ).data
        },
        status=201
    )


# ------------------------------------------
# SUBMIT FEEDBACK
# ------------------------------------------

@api_view(['POST'])
def submit_feedback(request, pk):

    if request.user.role != 'CITIZEN':

        return Response(
            {"error": "Only citizens can submit feedback"},
            status=403
        )

    with transaction.atomic():

        complaint = get_object_or_404(
            Complaint.objects.select_for_update(),
            id=pk,
            citizen=request.user
        )

        if complaint.status not in ['RESOLVED', 'CLOSED']:

            return Response(
                {
                    "error": "Feedback is allowed only for resolved complaints"
                },
                status=400
            )

        if Feedback.objects.filter(complaint=complaint).exists():

            return Response(
                {"error": "Feedback has already been submitted"},
                status=400
            )

        serializer = FeedbackSerializer(
            data=request.data,
            context={'request': request}
        )

        if serializer.is_valid():

            feedback = serializer.save(
                complaint=complaint,
                citizen=request.user
            )

            return Response(
                {
                    "message": "Feedback submitted successfully",
                    "data": FeedbackSerializer(feedback).data
                },
                status=201
            )

        return Response(
            serializer.errors,
            status=400
        )


# ------------------------------------------
# CITIZEN DASHBOARD
# ------------------------------------------

@api_view(['GET'])
def citizen_dashboard(request):

    if request.user.role != 'CITIZEN':

        return Response(
            {"error": "Only citizens can access this dashboard"},
            status=403
        )

    complaints = Complaint.objects.filter(
        citizen=request.user
    )

    total_complaints = complaints.count()

    pending_complaints = complaints.filter(
        status__in=[
            'SUBMITTED',
            'UNDER_REVIEW',
            'ASSIGNED'
        ]
    ).count()

    in_progress_complaints = complaints.filter(
        status='IN_PROGRESS'
    ).count()

    resolved_complaints = complaints.filter(
        status__in=['RESOLVED', 'CLOSED']
    ).count()

    recent_complaints = complaints.order_by(
        '-created_at'
    )[:5]

    serializer = ComplaintSerializer(
        recent_complaints,
        many=True
    )

    return Response({
        "total_complaints": total_complaints,
        "pending_complaints": pending_complaints,
        "in_progress_complaints": in_progress_complaints,
        "resolved_complaints": resolved_complaints,
        "recent_complaints": serializer.data
    })


# ------------------------------------------
# ADMIN DASHBOARD
# ------------------------------------------

@api_view(['GET'])
def admin_dashboard(request):

    if request.user.role != 'ADMIN':

        return Response(
            {"error": "Only admins can access this dashboard"},
            status=403
        )

    complaints = Complaint.objects.all()

    total_complaints = complaints.count()

    submitted = complaints.filter(status='SUBMITTED').count()
    under_review = complaints.filter(status='UNDER_REVIEW').count()
    assigned = complaints.filter(status='ASSIGNED').count()
    in_progress = complaints.filter(status='IN_PROGRESS').count()
    resolved = complaints.filter(status='RESOLVED').count()
    closed = complaints.filter(status='CLOSED').count()
    rejected = complaints.filter(status='REJECTED').count()

    recent_complaints = complaints.order_by('-created_at')[:5]

    serializer = ComplaintSerializer(
        recent_complaints,
        many=True
    )

    return Response({
        "total_complaints": total_complaints,
        "submitted": submitted,
        "under_review": under_review,
        "assigned": assigned,
        "in_progress": in_progress,
        "resolved": resolved,
        "closed": closed,
        "rejected": rejected,
        "recent_complaints": serializer.data
    })


# ------------------------------------------
# WORKER WORK HISTORY
# ------------------------------------------

@api_view(['GET'])
def worker_work_history(request):

    if request.user.role != 'WORKER':

        return Response(
            {"error": "Only workers can access work history"},
            status=403
        )

    assignments = Assignment.objects.filter(
        worker=request.user
    ).select_related(
        'complaint',
        'complaint__category',
        'complaint__category__department'
    ).order_by('-assigned_at')

    history = []

    for assignment in assignments:

        history.append({
            "assignment": AssignmentSerializer(assignment).data,
            "complaint": ComplaintSerializer(
                assignment.complaint
            ).data
        })

    return Response(history)
