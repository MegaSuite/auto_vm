from rest_framework import serializers
from .models import User


class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ['id', 'username', 'phone', 'created_time', 'is_deleted']
        read_only_fields = ['id', 'created_time', 'is_deleted']
