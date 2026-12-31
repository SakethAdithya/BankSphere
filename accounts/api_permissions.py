from rest_framework.permissions import BasePermission


class IsCustomer(BasePermission):

    message = 'A valid customer account is required.'

    def has_permission(self, request, view):

        return bool(
            request.user
            and request.user.is_authenticated
            and request.user.is_active
            and hasattr(request.user, 'customer_profile')
        )