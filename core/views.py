from rest_framework import viewsets, generics, status
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated, AllowAny
from rest_framework.response import Response
from django.db import transaction
from django.shortcuts import get_object_or_404
from .models import Service, TimeSlot, Booking
from .serializers import (ServiceSerializer, TimeSlotSerializer, BookingSerializer,
                          UserSerializer, RegisterSerializer, PasswordChangeSerializer,
                          CustomTokenObtainPairSerializer)
from .permissions import IsServiceOwnerOrAdmin, IsSlotOwnerOrAdmin, IsBookingOwnerOrAdmin
from django.contrib.auth import get_user_model
from rest_framework_simplejwt.views import TokenObtainPairView
from rest_framework_simplejwt.tokens import RefreshToken

User = get_user_model()

class CustomTokenObtainPairView(TokenObtainPairView):
    serializer_class = CustomTokenObtainPairSerializer

class RegisterView(generics.CreateAPIView):
    queryset = User.objects.all()
    permission_classes = (AllowAny,)
    serializer_class = RegisterSerializer

class ProfileView(generics.RetrieveUpdateAPIView):
    serializer_class = UserSerializer
    permission_classes = (IsAuthenticated,)
    def get_object(self):
        return self.request.user

class ChangePasswordView(generics.UpdateAPIView):
    serializer_class = PasswordChangeSerializer
    permission_classes = (IsAuthenticated,)
    def get_object(self):
        return self.request.user
    def update(self, request, *args, **kwargs):
        user = self.get_object()
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        if not user.check_password(serializer.validated_data['old_password']):
            return Response({'old_password':['Wrong password.']}, status=status.HTTP_400_BAD_REQUEST)
        user.set_password(serializer.validated_data['new_password'])
        user.save()
        return Response({'detail':'Password updated.'})

class LogoutView(generics.GenericAPIView):
    permission_classes = (IsAuthenticated,)
    def post(self, request, *args, **kwargs):
        try:
            refresh_token = request.data['refresh']
            token = RefreshToken(refresh_token)
            token.blacklist()
            return Response(status=status.HTTP_205_RESET_CONTENT)
        except Exception as e:
            return Response(status=status.HTTP_400_BAD_REQUEST)

class ServiceViewSet(viewsets.ModelViewSet):
    queryset = Service.objects.all()
    serializer_class = ServiceSerializer

    def get_permissions(self):
        from .permissions import IsStaffOrAdmin
        if self.request.method == 'POST':
            return [IsAuthenticated(), IsStaffOrAdmin()]
        if self.request.method in ('PUT','PATCH','DELETE'):
            return [IsAuthenticated(), IsServiceOwnerOrAdmin()]
        return [AllowAny(),]

    def perform_create(self, serializer):
        user = self.request.user
        serializer.save(owner=user)

    def get_object(self):
        obj = super().get_object()
        if self.request.method in ('PUT','PATCH','DELETE'):
            if not (self.request.user == obj.owner or self.request.user.role == 'admin'):
                from rest_framework.exceptions import PermissionDenied
                raise PermissionDenied('Only owner or admin can modify')
        return obj

class TimeSlotViewSet(viewsets.ModelViewSet):
    queryset = TimeSlot.objects.all()
    serializer_class = TimeSlotSerializer

    def get_permissions(self):
        from .permissions import IsStaffOrAdmin
        if self.request.method == 'POST':
            return [IsAuthenticated(), IsStaffOrAdmin()]
        if self.request.method in ('PUT','PATCH','DELETE'):
            return [IsAuthenticated(), IsSlotOwnerOrAdmin()]
        return [AllowAny(),]

    def perform_create(self, serializer):
        serializer.save()

    def get_queryset(self):
        qs = super().get_queryset()
        service_id = self.request.query_params.get('service')
        if service_id:
            qs = qs.filter(service_id=service_id)
        return qs

    def get_object(self):
        obj = super().get_object()
        if self.request.method in ('PUT','PATCH','DELETE'):
            if not (self.request.user == obj.service.owner or self.request.user.role == 'admin'):
                from rest_framework.exceptions import PermissionDenied
                raise PermissionDenied('Only service owner or admin can modify slot')
        return obj

class BookingViewSet(viewsets.ModelViewSet):
    queryset = Booking.objects.all()
    serializer_class = BookingSerializer

    def get_permissions(self):
        if self.action in ('create',):
            return [IsAuthenticated(),]
        if self.action in ('destroy','partial_update','update'):
            return [IsAuthenticated(),]
        return [IsAuthenticated(),]

    def get_queryset(self):
        user = self.request.user
        if self.request.user.is_authenticated and self.request.user.role == 'admin':
            return Booking.objects.all()
        return Booking.objects.filter(user=user)

    @transaction.atomic
    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data, context={'request': request})
        serializer.is_valid(raise_exception=True)
        slot = serializer.validated_data['slot_id']
        if slot.status != 'free':
            return Response({'detail':'Slot not available'}, status=status.HTTP_400_BAD_REQUEST)
        booking = serializer.save()
        out = BookingSerializer(booking, context={'request': request})
        return Response(out.data, status=status.HTTP_201_CREATED)

    def destroy(self, request, *args, **kwargs):
        booking = self.get_object()
        user = request.user
        if not (booking.user == user or booking.slot.service.owner == user or user.role == 'admin'):
            return Response({'detail':'Not allowed'}, status=status.HTTP_403_FORBIDDEN)
        booking.status = 'cancelled'
        booking.save()
        slot = booking.slot
        slot.status = 'free'
        slot.save()
        return Response(status=status.HTTP_204_NO_CONTENT)
