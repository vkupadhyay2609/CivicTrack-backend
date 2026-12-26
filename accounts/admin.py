from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from .models import User

class CustomUserAdmin(UserAdmin):
    fieldsets = UserAdmin.fieldsets + (
        ('CivicTrack Details',{
            'fields':('role','phone')
        }),
    )

    add_fieldsets = UserAdmin.add_fieldsets + (
        ('CivicTrack Details',{
            'fields':('email','role','phone')
        }),
    )
    list_display = (
        'username',
        'email',
        'role',
        'is_staff',
        'is_active'
    )
admin.site.register(User,UserAdmin) 