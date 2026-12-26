
from django.db.models import ProtectedError
from django.shortcuts import get_object_or_404

from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from .models import Category
from .serializers import CategorySerializer


@api_view(['GET', 'POST', 'PUT', 'PATCH', 'DELETE'])
@permission_classes([IsAuthenticated])
def get_categories(request):

    # GET - Retrieve all categories
    if request.method == 'GET':

        categories = Category.objects.select_related(
            'department'
        ).order_by('name')

        serializer = CategorySerializer(
            categories,
            many=True
        )

        return Response(serializer.data)

    # Only Admin can modify categories
    if request.user.role != 'ADMIN':

        return Response(
            {"error": "Only admins can manage categories"},
            status=403
        )

    # POST - Create category
    if request.method == 'POST':

        serializer = CategorySerializer(data=request.data)

        if serializer.is_valid():

            category = serializer.save()

            return Response(
                CategorySerializer(category).data,
                status=201
            )

        return Response(
            serializer.errors,
            status=400
        )

    # PUT/PATCH - Update category
    elif request.method in ['PUT', 'PATCH']:

        category_id = request.data.get('id')

        if not category_id:

            return Response(
                {"error": "Category ID is required"},
                status=400
            )

        category = get_object_or_404(
            Category,
            id=category_id
        )

        serializer = CategorySerializer(
            category,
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

    # DELETE - Delete category
    elif request.method == 'DELETE':

        category_id = request.data.get('id')

        if not category_id:

            return Response(
                {"error": "Category ID is required"},
                status=400
            )

        category = get_object_or_404(
            Category,
            id=category_id
        )

        try:
            category.delete()

        except ProtectedError:

            return Response(
                {
                    "error": (
                        "This category cannot be deleted because "
                        "complaints are associated with it."
                    )
                },
                status=400
            )

        return Response(
            {"message": "Category deleted successfully"},
            status=200
        )
