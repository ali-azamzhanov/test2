from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from .models import CustomUser, Service, TimeSlot, Booking
from django.forms import ModelForm

class UserAdmin(BaseUserAdmin):
    list_display = ('email','first_name','last_name','role','is_staff')
    ordering = ('email',)
    search_fields = ('email',)
    fieldsets = (
        (None, {'fields': ('email','password')}),
        ('Personal', {'fields': ('first_name','last_name')}),
        ('Permissions', {'fields': ('role','is_staff','is_superuser')}),
    )
    add_fieldsets = (
        (None, {'classes': ('wide',),'fields': ('email','password1','password2')}),
    )

admin.site.register(CustomUser, UserAdmin)
admin.site.register(Service)
admin.site.register(TimeSlot)
admin.site.register(Booking)
