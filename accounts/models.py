from django.contrib.auth.models import User
from django.db import models
from django.db.models.signals import post_save
from django.dispatch import receiver


class Profile(models.Model):
    ORGANIZER = 'organizer'
    CAPTAIN = 'captain'
    ROLE_CHOICES = [
        (ORGANIZER, 'Organizer'),
        (CAPTAIN, 'Captain'),
    ]

    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='profile')
    role = models.CharField(max_length=20, choices=ROLE_CHOICES, default=CAPTAIN)

    def __str__(self):
        return f'{self.user.username} ({self.get_role_display()})'


def is_organizer(user):
    if not user.is_authenticated:
        return False
    if user.is_superuser:
        return True
    return Profile.objects.filter(user=user, role=Profile.ORGANIZER).exists()


def is_captain(user):
    if not user.is_authenticated:
        return False
    return Profile.objects.filter(user=user, role=Profile.CAPTAIN).exists()


@receiver(post_save, sender=User)
def create_captain_profile(sender, instance, created, **kwargs):
    if created:
        Profile.objects.create(user=instance, role=Profile.CAPTAIN)
