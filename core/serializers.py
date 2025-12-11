from rest_framework import serializers
from .models import CustomUser, Service, TimeSlot, Booking
from django.contrib.auth import get_user_model
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer

User = get_user_model()

class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ('id','email','first_name','last_name','role','date_joined')

class RegisterSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True)
    class Meta:
        model = User
        fields = ('email','password','first_name','last_name')
    def create(self, validated):
        return User.objects.create_user(email=validated['email'],
                                       password=validated['password'],
                                       first_name=validated.get('first_name',''),
                                       last_name=validated.get('last_name',''))

class PasswordChangeSerializer(serializers.Serializer):
    old_password = serializers.CharField(required=True)
    new_password = serializers.CharField(required=True)

class ServiceSerializer(serializers.ModelSerializer):
    owner = UserSerializer(read_only=True)
    class Meta:
        model = Service
        fields = ('id','name','description','price','owner')

class TimeSlotSerializer(serializers.ModelSerializer):
    service = serializers.PrimaryKeyRelatedField(queryset=Service.objects.all())
    class Meta:
        model = TimeSlot
        fields = ('id','service','date','start_time','end_time','status')
    
    def validate(self, attrs):
        start = attrs.get('start_time')
        end = attrs.get('end_time')
        service = attrs.get('service')
        date = attrs.get('date')
        if start and end and end <= start:
            raise serializers.ValidationError({'end_time':'end_time must be after start_time'})
        # Проверка пересечений: для заданной услуги и даты не должно быть пересекающихся слотов
        if service and date and start and end:
            overlapping = TimeSlot.objects.filter(service=service, date=date).exclude(
                id=getattr(self.instance, 'id', None)
            ).filter(
                start_time__lt=end,
                end_time__gt=start,
            )
            if overlapping.exists():
                raise serializers.ValidationError('Time slot overlaps with existing slot')
        return attrs

class BookingSerializer(serializers.ModelSerializer):
    user = UserSerializer(read_only=True)
    slot = TimeSlotSerializer(read_only=True)
    slot_id = serializers.PrimaryKeyRelatedField(write_only=True, queryset=TimeSlot.objects.all())
    class Meta:
        model = Booking
        fields = ('id','slot','slot_id','user','created_at','status')
        read_only_fields = ('id','created_at','user','slot','status')

    def create(self, validated):
        slot = validated.pop('slot_id')
        user = self.context['request'].user
        booking = Booking.objects.create(slot=slot, user=user, status='booked')
        slot.status = 'booked'
        slot.save()
        return booking

    def validate_slot_id(self, value):
        # ensure slot is free at time of validation
        if value.status != 'free':
            raise serializers.ValidationError('Slot is not available')
        return value

class CustomTokenObtainPairSerializer(TokenObtainPairSerializer):
    @classmethod
    def get_token(cls, user):
        token = super().get_token(user)
        token['email'] = user.email
        token['role'] = user.role
        token['id'] = user.id
        return token
    def validate(self, attrs):
        data = super().validate(attrs)
        data.update({'id': self.user.id, 'email': self.user.email, 'role': self.user.role})
        return data
