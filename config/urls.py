from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    path('admin/', admin.site.urls),
    path('teams/', include('teams.urls')),
    path('tournaments/', include('tournaments.urls')),
    path('', include('accounts.urls')),
]
