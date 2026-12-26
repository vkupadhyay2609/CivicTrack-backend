
from django.db import transaction
from django.shortcuts import get_object_or_404

from rest_framework.decorators import api_view, permission_classes
from rest_framework.response import Response
from rest_framework import status
from rest_framework.permissions import IsAuthenticated, AllowAny

from .models import User
from .serializers import RegisterSerializer, WorkerSerializer
from complaints.models import Complaint


# GET USER PROFILE

@api_view(['GET'])
@permission_classes([IsAuthenticated])
def user_profile(request):

    user = request.user

    return Response({
        "username": user.username,
        "email": user.email,
        "phone": user.phone,
        "role": user.role
    })


# REGISTER CITIZEN

@api_view(['POST'])
@permission_classes([AllowAny])
def register_user(request):

    serializer = RegisterSerializer(data=request.data)

    if serializer.is_valid():

        user = serializer.save()

        return Response(
            {
                "message": "User registered successfully",
                "username": user.username,
                "email": user.email
            },
            status=status.HTTP_201_CREATED
        )

    return Response(
        serializer.errors,
        status=status.HTTP_400_BAD_REQUEST
    )


# WORKER MANAGEMENT

@api_view(['GET', 'POST', 'PUT', 'PATCH', 'DELETE'])
@permission_classes([IsAuthenticated])
def manage_workers(request):

    # Only Admin can manage workers
    if request.user.role != 'ADMIN':

        return Response(
            {"error": "Only admins can manage workers"},
            status=status.HTTP_403_FORBIDDEN
        )

    # GET - Retrieve all workers
    if request.method == 'GET':

        workers = User.objects.filter(
            role='WORKER'
        ).order_by('username')

        serializer = WorkerSerializer(
            workers,
            many=True
        )

        return Response(serializer.data)

    # POST - Create a worker
    elif request.method == 'POST':

        serializer = WorkerSerializer(data=request.data)

        if serializer.is_valid():

            worker = serializer.save()

            return Response(
                {
                    "message": "Worker created successfully",
                    "data": WorkerSerializer(worker).data
                },
                status=status.HTTP_201_CREATED
            )

        return Response(
            serializer.errors,
            status=status.HTTP_400_BAD_REQUEST
        )

    # PUT/PATCH - Update worker
    elif request.method in ['PUT', 'PATCH']:

        worker_id = request.data.get('id')

        if not worker_id:

            return Response(
                {"error": "Worker ID is required"},
                status=status.HTTP_400_BAD_REQUEST
            )

        with transaction.atomic():

            worker = get_object_or_404(
                User.objects.select_for_update(),
                id=worker_id,
                role='WORKER'
            )

            serializer = WorkerSerializer(
                worker,
                data=request.data,
                partial=request.method == 'PATCH'
            )

            if not serializer.is_valid():

                return Response(
                    serializer.errors,
                    status=status.HTTP_400_BAD_REQUEST
                )

            new_is_active = serializer.validated_data.get(
                'is_active',
                worker.is_active
            )

            # Check active complaints before deactivation
            # or reactivation.
            if new_is_active != worker.is_active:

                active_complaints = Complaint.objects.filter(
                    assigned_to=worker,
                    status__in=['ASSIGNED', 'IN_PROGRESS']
                )

                if active_complaints.exists():

                    return Response(
                        {
                            "error": (
                                "This worker has active complaints. "
                                "Reassign them before changing account status."
                            )
                        },
                        status=status.HTTP_400_BAD_REQUEST
                    )

            worker = serializer.save()

        return Response(
            {
                "message": "Worker updated successfully",
                "data": WorkerSerializer(worker).data
            },
            status=status.HTTP_200_OK
        )

    # DELETE - Soft deactivate worker
    elif request.method == 'DELETE':

        worker_id = request.data.get('id')

        if not worker_id:

            return Response(
                {"error": "Worker ID is required"},
                status=status.HTTP_400_BAD_REQUEST
            )

        with transaction.atomic():

            worker = get_object_or_404(
                User.objects.select_for_update(),
                id=worker_id,
                role='WORKER'
            )

            if not worker.is_active:

                return Response(
                    {"error": "Worker is already inactive"},
                    status=status.HTTP_400_BAD_REQUEST
                )

            active_complaints = Complaint.objects.filter(
                assigned_to=worker,
                status__in=['ASSIGNED', 'IN_PROGRESS']
            )

            if active_complaints.exists():

                return Response(
                    {
                        "error": (
                            "This worker has active complaints. "
                            "Reassign them before deactivating the account."
                        )
                    },
                    status=status.HTTP_400_BAD_REQUEST
                )

            worker.is_active = False

            worker.save(
                update_fields=['is_active']
            )

        return Response(
            {"message": "Worker deactivated successfully"},
            status=status.HTTP_200_OK
        )
