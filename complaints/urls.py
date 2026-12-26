
from django.urls import path

from .views import (
    test_api,
    get_complaints,
    get_complaint,
    create_complaint,
    update_complaint,
    delete_complaint,
    update_complaint_status,
    update_complaint_priority,
    get_complaint_history,
    assign_complaint,
    worker_dashboard,
    upload_complaint_image,
    submit_feedback,
    citizen_dashboard,
    admin_dashboard,
    worker_work_history
)


urlpatterns = [

    # Test
    path('test/', test_api, name='test-api'),

    # Complaint CRUD
    path('', get_complaints, name='get-complaints'),
    path('create/', create_complaint, name='create-complaint'),
    path('<int:pk>/', get_complaint, name='get-complaint'),
    path('<int:pk>/update/', update_complaint, name='update-complaint'),
    path('<int:pk>/delete/', delete_complaint, name='delete-complaint'),

    # Complaint status and history
    path('<int:pk>/status/', update_complaint_status, name='update-status'),
    path('<int:pk>/priority/', update_complaint_priority, name='update-complaint-priority'),
    path('<int:pk>/history/', get_complaint_history, name='complaint-history'),

    # Assignment
    path('assign/', assign_complaint, name='assign-complaint'),

    # Worker
    path('worker/dashboard/', worker_dashboard, name='worker-dashboard'),
    # Worker Work History
    path('worker/history/',worker_work_history,name='worker-work-history'),
    
    # Images
    path('upload-image/', upload_complaint_image, name='upload-image'),

    # Feedback
    path('<int:pk>/feedback/', submit_feedback, name='submit-feedback'),

    # Dashboards
    path('citizen/dashboard/', citizen_dashboard, name='citizen-dashboard'),
    path('admin/dashboard/', admin_dashboard, name='admin-dashboard'),

]
