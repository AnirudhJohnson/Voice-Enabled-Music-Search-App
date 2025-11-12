from rest_framework import serializers
from .models import Artist, Album, Track, SearchHistory, Favorite, Genre


class ArtistSerializer(serializers.ModelSerializer):
    """Serializer for Artist model"""
    
    class Meta:
        model = Artist
        fields = ['id', 'spotify_id', 'name', 'image_url', 'genres', 'popularity', 'created_at']
        read_only_fields = ['id', 'created_at']


class AlbumSerializer(serializers.ModelSerializer):
    """Serializer for Album model"""
    artist_name = serializers.CharField(source='artist.name', read_only=True)
    artist_id = serializers.IntegerField(source='artist.id', read_only=True)
    
    class Meta:
        model = Album
        fields = [
            'id', 'spotify_id', 'name', 'artist', 'artist_name', 'artist_id',
            'release_date', 'image_url', 'total_tracks', 'album_type', 'created_at'
        ]
        read_only_fields = ['id', 'created_at']


class TrackSerializer(serializers.ModelSerializer):
    """Serializer for Track model"""
    artist_name = serializers.CharField(source='artist.name', read_only=True)
    album_name = serializers.CharField(source='album.name', read_only=True)
    duration_formatted = serializers.CharField(read_only=True)
    album_image = serializers.URLField(source='album.image_url', read_only=True)
    
    class Meta:
        model = Track
        fields = [
            'id', 'spotify_id', 'name', 'artist', 'artist_name', 
            'album', 'album_name', 'album_image', 'duration_ms', 
            'duration_formatted', 'preview_url', 'track_number', 
            'explicit', 'popularity', 'isrc', 'created_at'
        ]
        read_only_fields = ['id', 'created_at', 'duration_formatted']


class TrackDetailSerializer(serializers.ModelSerializer):
    """Detailed serializer for Track with nested relationships"""
    artist = ArtistSerializer(read_only=True)
    album = AlbumSerializer(read_only=True)
    duration_formatted = serializers.CharField(read_only=True)
    genres = serializers.SerializerMethodField()
    
    class Meta:
        model = Track
        fields = [
            'id', 'spotify_id', 'name', 'artist', 'album', 
            'duration_ms', 'duration_formatted', 'preview_url', 
            'track_number', 'explicit', 'popularity', 'isrc', 
            'genres', 'created_at'
        ]
        read_only_fields = ['id', 'created_at', 'duration_formatted']
    
    def get_genres(self, obj):
        return [genre.name for genre in obj.genres.all()]


class SearchHistorySerializer(serializers.ModelSerializer):
    """Serializer for SearchHistory model"""
    username = serializers.CharField(source='user.username', read_only=True)
    
    class Meta:
        model = SearchHistory
        fields = [
            'id', 'user', 'username', 'session_key', 'query', 
            'search_type', 'results_count', 'is_voice_search', 
            'timestamp'
        ]
        read_only_fields = ['id', 'timestamp']


class FavoriteSerializer(serializers.ModelSerializer):
    """Serializer for Favorite model"""
    track = TrackSerializer(read_only=True)
    track_id = serializers.IntegerField(write_only=True)
    
    class Meta:
        model = Favorite
        fields = ['id', 'user', 'track', 'track_id', 'created_at']
        read_only_fields = ['id', 'user', 'created_at']
    
    def create(self, validated_data):
        validated_data['user'] = self.context['request'].user
        return super().create(validated_data)


class GenreSerializer(serializers.ModelSerializer):
    """Serializer for Genre model"""
    track_count = serializers.SerializerMethodField()
    
    class Meta:
        model = Genre
        fields = ['id', 'name', 'description', 'track_count', 'created_at']
        read_only_fields = ['id', 'created_at']
    
    def get_track_count(self, obj):
        return obj.tracks.count()


class SearchRequestSerializer(serializers.Serializer):
    """Serializer for search request validation"""
    query = serializers.CharField(max_length=255, required=True)
    search_type = serializers.ChoiceField(
        choices=['general', 'artist', 'album', 'track', 'genre'],
        default='general',
        required=False
    )
    is_voice_search = serializers.BooleanField(default=False, required=False)
    limit = serializers.IntegerField(default=20, min_value=1, max_value=50, required=False)