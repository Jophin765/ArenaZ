from django.urls import path

from . import views

urlpatterns = [
    path('', views.tournament_list, name='tournament_list'),
    path('create/', views.tournament_create, name='tournament_create'),
    path('champions/', views.champion_archive, name='champion_archive'),
    path('registrations/<int:pk>/approve/', views.approve_registration, name='approve_registration'),
    path('registrations/<int:pk>/reject/', views.reject_registration, name='reject_registration'),
    path('matches/<int:pk>/result/', views.enter_result, name='enter_result'),
    path('matches/<int:pk>/start/', views.start_match, name='start_match'),
    path('<int:pk>/', views.tournament_detail, name='tournament_detail'),
    path('<int:pk>/edit/', views.tournament_edit, name='tournament_edit'),
    path('<int:pk>/delete/', views.tournament_delete, name='tournament_delete'),
    path('<int:pk>/open/', views.open_registration, name='open_registration'),
    path('<int:pk>/close/', views.close_registration, name='close_registration'),
    path('<int:pk>/register/', views.register_team, name='register_team'),
    path('<int:pk>/registrations/', views.registration_list, name='registration_list'),
    path('<int:pk>/bracket/', views.bracket, name='bracket'),
    path('<int:pk>/standings/', views.standings, name='standings'),
    path(
        '<int:pk>/bracket/generate/',
        views.generate_tournament_bracket,
        name='generate_bracket',
    ),
]
