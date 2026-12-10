from django.db import models

# Create your models here.
class Album(models.Model):
    title = models.CharField(max_length=200)
    artist = models.CharField(max_length=200)
    year = models.IntegerField(null=True, blank=True)
    cover_url = models.URLField(blank=True)
    external_id = models.CharField(max_length=100, unique=True)

    def __str__(self):
        return f"{self.title} by {self.artist}"