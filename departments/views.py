
from django.db.models import ProtectedError
from django.shortcuts import get_object_or_404

from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from .models import Department
from .serializers import DepartmentSerializer


@api_view(['GET', 'POST', 'PUT', 'PATCH', 'DELETE'])
@permission_classes([IsAuthenticated])
def get_departments(request):

    # GET - Retrieve all departments
    if request.method == 'GET':

        departments = Department.objects.all().order_by('name')

        serializer = DepartmentSerializer(
            departments,
            many=True
        )

        return Response(serializer.data)

    # Only Admin can modify departments
    if request.user.role != 'ADMIN':

        return Response(
            {"error": "Only admins can manage departments"},
            status=403
        )

    # POST - Create department
    if request.method == 'POST':

        serializer = DepartmentSerializer(data=request.data)

        if serializer.is_valid():

            department = serializer.save()

            return Response(
                DepartmentSerializer(department).data,
                status=201
            )

        return Response(
            serializer.errors,
            status=400
        )

    # PUT/PATCH - Update department
    elif request.method in ['PUT', 'PATCH']:

        department_id = request.data.get('id')

        if not department_id:

            return Response(
                {"error": "Department ID is required"},
                status=400
            )

        department = get_object_or_404(
            Department,
            id=department_id
        )

        serializer = DepartmentSerializer(
            department,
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

    # DELETE - Delete department
    elif request.method == 'DELETE':

        department_id = request.data.get('id')

        if not department_id:

            return Response(
                {"error": "Department ID is required"},
                status=400
            )

        department = get_object_or_404(
            Department,
            id=department_id
        )

        try:
            department.delete()

        except ProtectedError:

            return Response(
                {
                    "error": (
                        "This department cannot be deleted because "
                        "it contains categories. Delete or move those "
                        "categories first."
                    )
                },
                status=400
            )

        return Response(
            {"message": "Department deleted successfully"},
            status=200
        )
