
from django.urls import path

from rest_framework_simplejwt.views import (
    TokenObtainPairView,
    TokenRefreshView
)

from .views import (
    register_user,
    user_profile,
    manage_workers
)


urlpatterns = [

    # Authentication
    path('register/', register_user, name='register'),
    path('login/', TokenObtainPairView.as_view(), name='token_obtain_pair'),
    path('token/refresh/', TokenRefreshView.as_view(), name='token_refresh'),

    # User profile
    path('profile/', user_profile, name='profile'),

    # Worker management
    path('workers/', manage_workers, name='manage-workers'),

]
