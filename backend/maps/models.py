from django.db import models

# Create your models here.
class Region(models.Model):
    country = models.CharField(max_length=255, blank=False, unique=True)
    county = models.CharField(max_length=255, blank=False, unique=True)
    landmarks = models.CharField(max_length=255, blank=True, unique=True)

    def __str__(self):
        return f"{self.country}, {self.county}, {self.landmarks}"
