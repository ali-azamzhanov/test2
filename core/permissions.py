from rest_framework import permissions

class IsServiceOwnerOrAdmin(permissions.BasePermission):
    def has_object_permission(self, request, view, obj):
        user = request.user
        if request.method in permissions.SAFE_METHODS:
            return True
        return user.is_authenticated and (obj.owner == user or user.role == 'admin')

class IsSlotOwnerOrAdmin(permissions.BasePermission):
    def has_object_permission(self, request, view, obj):
        user = request.user
        if request.method in permissions.SAFE_METHODS:
            return True
        return user.is_authenticated and (obj.service.owner == user or user.role == 'admin')

class IsBookingOwnerOrAdmin(permissions.BasePermission):
    def has_object_permission(self, request, view, obj):
        user = request.user
        if request.method in permissions.SAFE_METHODS:
            return True
        return user.is_authenticated and (obj.user == user or obj.slot.service.owner == user or user.role == 'admin')


class IsStaffOrAdmin(permissions.BasePermission):
    """Разрешает доступ только пользователям с ролью 'staff' или 'admin'."""
    def has_permission(self, request, view):
        user = request.user
        return bool(user and user.is_authenticated and (user.role == 'staff' or user.role == 'admin'))
