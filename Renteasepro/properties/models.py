from django.db import models

# Create your models here.
from django.db import models
from django.conf import settings


class Property(models.Model):

    PROPERTY_TYPE_CHOICES = [
        ('apartment', 'Apartment'),
        ('hostel', 'Hostel'),
        ('house', 'House'),
        ('commercial', 'Commercial'),
    ]

    STATUS_CHOICES = [
        ('active', 'Active'),
        ('inactive', 'Inactive'),
    ]

    property_admin = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='properties'
    )

    name = models.CharField(max_length=150)

    property_type = models.CharField(
        max_length=20,
        choices=PROPERTY_TYPE_CHOICES
    )

    address_line = models.CharField(max_length=255)

    city = models.CharField(max_length=100)

    state = models.CharField(max_length=100)

    pincode = models.CharField(max_length=6)

    total_rooms = models.PositiveIntegerField()

    description = models.TextField(blank=True)

    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default='active'
    )

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('name', 'address_line')

    def __str__(self):
        return self.name