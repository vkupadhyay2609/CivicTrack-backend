from django.urls import path
from .views import get_departments

urlpatterns = [
    path('',get_departments,name = 'get-departments'),
]