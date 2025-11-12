from django.contrib import admin
from django.db.models import Count
from .models import Artist, Album, Track, SearchHistory, Favorite, Genre


@admin.register(Artist)
class ArtistAdmin(admin.ModelAdmin):
    list_display = ['name', 'popularity', 'spotify_id', 'created_at']
    list_filter = ['popularity', 'created_at']
    search_fields = ['name', 'spotify_id']
    readonly_fields = ['created_at', 'updated_at']
    ordering = ['-popularity', 'name']
    
    fieldsets = (
        ('Basic Information', {
            'fields': ('name', 'spotify_id', 'image_url')
        }),
        ('Details', {
            'fields': ('genres', 'popularity')
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )


@admin.register(Album)
class AlbumAdmin(admin.ModelAdmin):
    list_display = ['name', 'artist', 'release_date', 'total_tracks', 'album_type', 'created_at']
    list_filter = ['album_type', 'release_date', 'created_at']
    search_fields = ['name', 'artist__name', 'spotify_id']
    readonly_fields = ['created_at', 'updated_at']
    autocomplete_fields = ['artist']
    ordering = ['-release_date', 'name']
    
    fieldsets = (
        ('Basic Information', {
            'fields': ('name', 'artist', 'spotify_id')
        }),
        ('Details', {
            'fields': ('release_date', 'album_type', 'total_tracks', 'image_url')
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )


@admin.register(Track)
class TrackAdmin(admin.ModelAdmin):
    list_display = ['name', 'artist', 'album', 'duration_formatted', 'popularity', 'explicit', 'created_at']
    list_filter = ['explicit', 'popularity', 'created_at']
    search_fields = ['name', 'artist__name', 'album__name', 'spotify_id', 'isrc']
    readonly_fields = ['created_at', 'updated_at', 'duration_formatted']
    autocomplete_fields = ['artist', 'album']
    ordering = ['-popularity', 'name']
    
    fieldsets = (
        ('Basic Information', {
            'fields': ('name', 'artist', 'album', 'spotify_id')
        }),
        ('Track Details', {
            'fields': ('duration_ms', 'duration_formatted', 'track_number', 'explicit', 'popularity')
        }),
        ('Media', {
            'fields': ('preview_url', 'isrc')
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )
    
    def get_queryset(self, request):
        qs = super().get_queryset(request)
        return qs.select_related('artist', 'album')


@admin.register(SearchHistory)
class SearchHistoryAdmin(admin.ModelAdmin):
    list_display = ['query', 'user_display', 'search_type', 'results_count', 'is_voice_search', 'timestamp']
    list_filter = ['search_type', 'is_voice_search', 'timestamp']
    search_fields = ['query', 'user__username', 'session_key', 'ip_address']
    readonly_fields = ['timestamp']
    date_hierarchy = 'timestamp'
    ordering = ['-timestamp']
    
    fieldsets = (
        ('Search Information', {
            'fields': ('query', 'search_type', 'results_count', 'is_voice_search')
        }),
        ('User Information', {
            'fields': ('user', 'session_key', 'ip_address', 'user_agent')
        }),
        ('Timestamp', {
            'fields': ('timestamp',)
        }),
    )
    
    def user_display(self, obj):
        return obj.user.username if obj.user else 'Anonymous'
    user_display.short_description = 'User'
    
    def get_queryset(self, request):
        qs = super().get_queryset(request)
        return qs.select_related('user')
    
    def has_add_permission(self, request):
        return False


@admin.register(Favorite)
class FavoriteAdmin(admin.ModelAdmin):
    list_display = ['user', 'track', 'created_at']
    list_filter = ['created_at']
    search_fields = ['user__username', 'track__name', 'track__artist__name']
    readonly_fields = ['created_at']
    autocomplete_fields = ['user', 'track']
    ordering = ['-created_at']
    
    def get_queryset(self, request):
        qs = super().get_queryset(request)
        return qs.select_related('user', 'track', 'track__artist')


@admin.register(Genre)
class GenreAdmin(admin.ModelAdmin):
    list_display = ['name', 'track_count', 'created_at']
    search_fields = ['name']
    readonly_fields = ['created_at']
    ordering = ['name']
    filter_horizontal = ['tracks']
    
    def track_count(self, obj):
        return obj.tracks.count()
    track_count.short_description = 'Number of Tracks'
    
    def get_queryset(self, request):
        qs = super().get_queryset(request)
        return qs.annotate(tracks_count=Count('tracks'))


# Customize admin site
admin.site.site_header = 'Voice Music Search Administration'
admin.site.site_title = 'Music Search Admin'
admin.site.index_title = 'Welcome to Voice Music Search Admin Panel'