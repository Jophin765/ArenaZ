from django.urls import path

from . import views

urlpatterns = [
    path('', views.team_list, name='team_list'),
    path('games/', views.game_list, name='game_list'),
    path('games/<int:pk>/', views.game_detail, name='game_detail'),
    path('create/', views.team_create, name='team_create'),
    path('players/<int:pk>/edit/', views.player_edit, name='player_edit'),
    path('players/<int:pk>/delete/', views.player_delete, name='player_delete'),
    path('<int:pk>/', views.team_detail, name='team_detail'),
    path('<int:pk>/edit/', views.team_edit, name='team_edit'),
    path('<int:pk>/delete/', views.team_delete, name='team_delete'),
    path('<int:pk>/players/add/', views.player_add, name='player_add'),
    path('<int:pk>/substitute/<int:match_pk>/', views.substitution_request, name='substitution_request'),
]
