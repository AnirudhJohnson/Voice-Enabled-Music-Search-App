# search/urls.py - App URLs
from django.urls import path, include
from rest_framework.routers import DefaultRouter
from . import views

router = DefaultRouter()
router.register(r'favorites', views.FavoriteViewSet, basename='favorite')

app_name = 'search'

urlpatterns = [
    # API endpoints
    path('api/', include(router.urls)),
    path('api/search/', views.search_music, name='search_music'),
    path('api/history/', views.search_history, name='search_history'),
    path('api/popular/', views.popular_searches, name='popular_searches'),
    path('api/trending/', views.trending_tracks, name='trending_tracks'),
    path('api/track/<int:track_id>/', views.track_detail, name='track_detail'),
    path('api/artist/<int:artist_id>/tracks/', views.artist_tracks, name='artist_tracks'),
    path('api/album/<int:album_id>/tracks/', views.album_tracks, name='album_tracks'),
    path('api/genres/', views.genres_list, name='genres_list'),
    path('api/genre/<int:genre_id>/tracks/', views.genre_tracks, name='genre_tracks'),
]
