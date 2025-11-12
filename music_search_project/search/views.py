from django.shortcuts import render
from django.db.models import Q, Count
from rest_framework import viewsets, status
from rest_framework.decorators import api_view, action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticatedOrReadOnly
from django.core.paginator import Paginator
from django.views.decorators.csrf import csrf_exempt
from django.utils.decorators import method_decorator

from .models import Artist, Album, Track, SearchHistory, Favorite, Genre
from .serializers import (
    ArtistSerializer, AlbumSerializer, TrackSerializer, 
    TrackDetailSerializer, SearchHistorySerializer, 
    FavoriteSerializer, GenreSerializer, SearchRequestSerializer
)
from .services import SpotifyService


def index(request):
    """Render the main application page"""
    return render(request, 'index.html')


@api_view(['GET'])
def search_music(request):
    """
    Main search endpoint for music
    Supports voice and text search
    """
    # Validate request
    serializer = SearchRequestSerializer(data=request.GET)
    if not serializer.is_valid():
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
    
    query = serializer.validated_data['query']
    search_type = serializer.validated_data.get('search_type', 'general')
    is_voice = serializer.validated_data.get('is_voice_search', False)
    limit = serializer.validated_data.get('limit', 20)
    
    # Initialize Spotify service
    spotify = SpotifyService()
    results = {'tracks': [], 'artists': [], 'albums': []}
    
    # Search based on type
    if search_type == 'track' or search_type == 'general':
        # Search local database first
        local_tracks = Track.objects.filter(
            Q(name__icontains=query) | Q(artist__name__icontains=query)
        ).select_related('artist', 'album')[:limit]
        
        # If insufficient results, search Spotify
        if local_tracks.count() < 5:
            spotify_tracks = spotify.search_tracks(query, limit)
            all_tracks = list(local_tracks) + spotify_tracks
        else:
            all_tracks = list(local_tracks)
        
        results['tracks'] = TrackSerializer(all_tracks[:limit], many=True).data
    
    if search_type == 'artist' or search_type == 'general':
        local_artists = Artist.objects.filter(name__icontains=query)[:limit]
        
        if local_artists.count() < 5:
            spotify_artists = spotify.search_artists(query, limit)
            all_artists = list(local_artists) + spotify_artists
        else:
            all_artists = list(local_artists)
        
        results['artists'] = ArtistSerializer(all_artists[:limit], many=True).data
    
    if search_type == 'album' or search_type == 'general':
        local_albums = Album.objects.filter(
            Q(name__icontains=query) | Q(artist__name__icontains=query)
        ).select_related('artist')[:limit]
        
        if local_albums.count() < 5:
            spotify_albums = spotify.search_albums(query, limit)
            all_albums = list(local_albums) + spotify_albums
        else:
            all_albums = list(local_albums)
        
        results['albums'] = AlbumSerializer(all_albums[:limit], many=True).data
    
    # Save search history
    try:
        user = request.user if request.user.is_authenticated else None
        session_key = request.session.session_key
        
        if not session_key and not user:
            request.session.create()
            session_key = request.session.session_key
        
        total_results = len(results['tracks']) + len(results['artists']) + len(results['albums'])
        
        SearchHistory.objects.create(
            user=user,
            session_key=session_key,
            query=query,
            search_type=search_type,
            results_count=total_results,
            is_voice_search=is_voice,
            ip_address=get_client_ip(request),
            user_agent=request.META.get('HTTP_USER_AGENT', '')[:500]
        )
    except Exception as e:
        print(f"Error saving search history: {e}")
    
    return Response(results, status=status.HTTP_200_OK)


@api_view(['GET'])
def search_history(request):
    """Get search history for current user or session"""
    limit = int(request.GET.get('limit', 10))
    
    if request.user.is_authenticated:
        history = SearchHistory.objects.filter(user=request.user)[:limit]
    else:
        session_key = request.session.session_key
        if session_key:
            history = SearchHistory.objects.filter(session_key=session_key)[:limit]
        else:
            history = SearchHistory.objects.none()
    
    serializer = SearchHistorySerializer(history, many=True)
    return Response(serializer.data, status=status.HTTP_200_OK)


@api_view(['GET'])
def popular_searches(request):
    """Get most popular search queries"""
    limit = int(request.GET.get('limit', 10))
    
    popular = SearchHistory.objects.values('query').annotate(
        count=Count('id')
    ).order_by('-count')[:limit]
    
    return Response(popular, status=status.HTTP_200_OK)


@api_view(['GET'])
def track_detail(request, track_id):
    """Get detailed information about a specific track"""
    try:
        track = Track.objects.select_related('artist', 'album').prefetch_related('genres').get(id=track_id)
        serializer = TrackDetailSerializer(track)
        return Response(serializer.data, status=status.HTTP_200_OK)
    except Track.DoesNotExist:
        return Response({'error': 'Track not found'}, status=status.HTTP_404_NOT_FOUND)


@api_view(['GET'])
def artist_tracks(request, artist_id):
    """Get all tracks by a specific artist"""
    try:
        artist = Artist.objects.get(id=artist_id)
        tracks = Track.objects.filter(artist=artist).select_related('album')
        
        # Pagination
        page = int(request.GET.get('page', 1))
        limit = int(request.GET.get('limit', 20))
        paginator = Paginator(tracks, limit)
        page_obj = paginator.get_page(page)
        
        serializer = TrackSerializer(page_obj, many=True)
        
        return Response({
            'tracks': serializer.data,
            'total': paginator.count,
            'page': page,
            'total_pages': paginator.num_pages
        }, status=status.HTTP_200_OK)
    except Artist.DoesNotExist:
        return Response({'error': 'Artist not found'}, status=status.HTTP_404_NOT_FOUND)


@api_view(['GET'])
def album_tracks(request, album_id):
    """Get all tracks from a specific album"""
    try:
        album = Album.objects.get(id=album_id)
        tracks = Track.objects.filter(album=album).select_related('artist').order_by('track_number')
        serializer = TrackSerializer(tracks, many=True)
        
        return Response({
            'album': AlbumSerializer(album).data,
            'tracks': serializer.data
        }, status=status.HTTP_200_OK)
    except Album.DoesNotExist:
        return Response({'error': 'Album not found'}, status=status.HTTP_404_NOT_FOUND)


class FavoriteViewSet(viewsets.ModelViewSet):
    """ViewSet for managing user favorites"""
    serializer_class = FavoriteSerializer
    permission_classes = [IsAuthenticatedOrReadOnly]
    
    def get_queryset(self):
        if self.request.user.is_authenticated:
            return Favorite.objects.filter(user=self.request.user).select_related('track__artist', 'track__album')
        return Favorite.objects.none()
    
    def create(self, request, *args, **kwargs):
        if not request.user.is_authenticated:
            return Response({'error': 'Authentication required'}, status=status.HTTP_401_UNAUTHORIZED)
        
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        # Check if already favorited
        track_id = serializer.validated_data['track_id']
        if Favorite.objects.filter(user=request.user, track_id=track_id).exists():
            return Response({'message': 'Track already in favorites'}, status=status.HTTP_200_OK)
        
        self.perform_create(serializer)
        headers = self.get_success_headers(serializer.data)
        return Response(serializer.data, status=status.HTTP_201_CREATED, headers=headers)
    
    @action(detail=False, methods=['delete'])
    def remove_by_track(self, request):
        """Remove favorite by track ID"""
        track_id = request.data.get('track_id')
        if not track_id:
            return Response({'error': 'track_id is required'}, status=status.HTTP_400_BAD_REQUEST)
        
        deleted_count, _ = Favorite.objects.filter(user=request.user, track_id=track_id).delete()
        
        if deleted_count > 0:
            return Response({'message': 'Favorite removed'}, status=status.HTTP_204_NO_CONTENT)
        return Response({'error': 'Favorite not found'}, status=status.HTTP_404_NOT_FOUND)


@api_view(['GET'])
def genres_list(request):
    """Get list of all genres"""
    genres = Genre.objects.all().annotate(track_count=Count('tracks'))
    serializer = GenreSerializer(genres, many=True)
    return Response(serializer.data, status=status.HTTP_200_OK)


@api_view(['GET'])
def genre_tracks(request, genre_id):
    """Get tracks by genre"""
    try:
        genre = Genre.objects.get(id=genre_id)
        tracks = genre.tracks.select_related('artist', 'album')
        
        # Pagination
        page = int(request.GET.get('page', 1))
        limit = int(request.GET.get('limit', 20))
        paginator = Paginator(tracks, limit)
        page_obj = paginator.get_page(page)
        
        serializer = TrackSerializer(page_obj, many=True)
        
        return Response({
            'genre': GenreSerializer(genre).data,
            'tracks': serializer.data,
            'total': paginator.count,
            'page': page,
            'total_pages': paginator.num_pages
        }, status=status.HTTP_200_OK)
    except Genre.DoesNotExist:
        return Response({'error': 'Genre not found'}, status=status.HTTP_404_NOT_FOUND)


@api_view(['GET'])
def trending_tracks(request):
    """Get trending tracks based on search popularity"""
    limit = int(request.GET.get('limit', 20))
    
    # Get most searched track names
    popular_queries = SearchHistory.objects.filter(
        search_type__in=['track', 'general']
    ).values('query')[:100]
    
    query_list = [item['query'] for item in popular_queries]
    
    # Find tracks matching popular queries
    tracks = Track.objects.filter(
        Q(name__in=query_list) | Q(artist__name__in=query_list)
    ).select_related('artist', 'album').order_by('-popularity')[:limit]
    
    serializer = TrackSerializer(tracks, many=True)
    return Response(serializer.data, status=status.HTTP_200_OK)


def get_client_ip(request):
    """Helper function to get client IP address"""
    x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
    if x_forwarded_for:
        ip = x_forwarded_for.split(',')[0]
    else:
        ip = request.META.get('REMOTE_ADDR')
    return ip