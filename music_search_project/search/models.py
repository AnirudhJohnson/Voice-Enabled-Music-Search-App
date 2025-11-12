from django.db import models
from django.contrib.auth.models import User
from django.utils import timezone


class Artist(models.Model):
    """Artist/Band information"""
    spotify_id = models.CharField(max_length=255, unique=True, null=True, blank=True)
    name = models.CharField(max_length=255, db_index=True)
    image_url = models.URLField(max_length=500, null=True, blank=True)
    genres = models.JSONField(default=list, blank=True)
    popularity = models.IntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-popularity', 'name']
        indexes = [
            models.Index(fields=['name', 'popularity']),
        ]

    def __str__(self):
        return self.name


class Album(models.Model):
    """Album information"""
    spotify_id = models.CharField(max_length=255, unique=True, null=True, blank=True)
    name = models.CharField(max_length=255, db_index=True)
    artist = models.ForeignKey(Artist, on_delete=models.CASCADE, related_name='albums')
    release_date = models.DateField(null=True, blank=True)
    image_url = models.URLField(max_length=500, null=True, blank=True)
    total_tracks = models.IntegerField(default=0)
    album_type = models.CharField(max_length=50, default='album')  # album, single, compilation
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-release_date', 'name']
        indexes = [
            models.Index(fields=['artist', 'release_date']),
        ]

    def __str__(self):
        return f"{self.name} - {self.artist.name}"


class Track(models.Model):
    """Music track/song information"""
    spotify_id = models.CharField(max_length=255, unique=True, null=True, blank=True)
    name = models.CharField(max_length=255, db_index=True)
    artist = models.ForeignKey(Artist, on_delete=models.CASCADE, related_name='tracks')
    album = models.ForeignKey(Album, on_delete=models.CASCADE, related_name='tracks', null=True, blank=True)
    duration_ms = models.IntegerField(default=0)  # Duration in milliseconds
    preview_url = models.URLField(max_length=500, null=True, blank=True)
    track_number = models.IntegerField(default=1)
    explicit = models.BooleanField(default=False)
    popularity = models.IntegerField(default=0)
    isrc = models.CharField(max_length=20, null=True, blank=True)  # International Standard Recording Code
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-popularity', 'name']
        indexes = [
            models.Index(fields=['name', 'popularity']),
            models.Index(fields=['artist', 'popularity']),
        ]

    def __str__(self):
        return f"{self.name} - {self.artist.name}"

    @property
    def duration_formatted(self):
        """Return duration in mm:ss format"""
        minutes = self.duration_ms // 60000
        seconds = (self.duration_ms % 60000) // 1000
        return f"{minutes}:{seconds:02d}"


class SearchHistory(models.Model):
    """User search history tracking"""
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='searches', null=True, blank=True)
    session_key = models.CharField(max_length=255, null=True, blank=True)  # For anonymous users
    query = models.CharField(max_length=255, db_index=True)
    search_type = models.CharField(max_length=50, default='general')  # general, artist, album, track, genre
    results_count = models.IntegerField(default=0)
    is_voice_search = models.BooleanField(default=False)
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    user_agent = models.CharField(max_length=500, null=True, blank=True)
    timestamp = models.DateTimeField(default=timezone.now, db_index=True)

    class Meta:
        ordering = ['-timestamp']
        verbose_name_plural = "Search histories"
        indexes = [
            models.Index(fields=['user', '-timestamp']),
            models.Index(fields=['session_key', '-timestamp']),
            models.Index(fields=['query', '-timestamp']),
        ]

    def __str__(self):
        user_display = self.user.username if self.user else 'Anonymous'
        return f"{user_display} - {self.query} ({self.timestamp.strftime('%Y-%m-%d %H:%M')})"


class Favorite(models.Model):
    """User favorite tracks"""
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='favorites')
    track = models.ForeignKey(Track, on_delete=models.CASCADE, related_name='favorited_by')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ['user', 'track']
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.user.username} - {self.track.name}"


class Genre(models.Model):
    """Music genres"""
    name = models.CharField(max_length=100, unique=True, db_index=True)
    description = models.TextField(blank=True)
    tracks = models.ManyToManyField(Track, related_name='genres', blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['name']

    def __str__(self):
        return self.name