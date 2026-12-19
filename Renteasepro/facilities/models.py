from django.db import models

# Create your models here.

from django.db import models
from properties.models import Property


class Facility(models.Model):
    property = models.ForeignKey(Property,on_delete=models.CASCADE,related_name='facilities')

    name = models.CharField(max_length=150)

    description = models.TextField(blank=True,null=True)

    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.name
