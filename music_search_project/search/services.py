import os
import base64
import requests
from datetime import datetime, timedelta
from django.core.cache import cache
from .models import Artist, Album, Track, Genre


class SpotifyService:
    """Service class for Spotify API integration"""
    
    BASE_URL = 'https://api.spotify.com/v1'
    AUTH_URL = 'https://accounts.spotify.com/api/token'
    
    def __init__(self):
        self.client_id = os.getenv('SPOTIFY_CLIENT_ID')
        self.client_secret = os.getenv('SPOTIFY_CLIENT_SECRET')
        self.access_token = None
        self.token_expires = None
    
    def get_access_token(self):
        """Get or refresh Spotify access token"""
        # Check if token exists in cache
        cached_token = cache.get('spotify_access_token')
        if cached_token:
            return cached_token
        
        # Request new token
        auth_str = f"{self.client_id}:{self.client_secret}"
        auth_bytes = auth_str.encode('utf-8')
        auth_base64 = base64.b64encode(auth_bytes).decode('utf-8')
        
        headers = {
            'Authorization': f'Basic {auth_base64}',
            'Content-Type': 'application/x-www-form-urlencoded'
        }
        
        data = {'grant_type': 'client_credentials'}
        
        try:
            response = requests.post(self.AUTH_URL, headers=headers, data=data)
            response.raise_for_status()
            
            token_data = response.json()
            access_token = token_data['access_token']
            expires_in = token_data['expires_in']
            
            # Cache token for slightly less than expiry time
            cache.set('spotify_access_token', access_token, timeout=expires_in - 60)
            
            return access_token
        except requests.exceptions.RequestException as e:
            print(f"Error getting Spotify access token: {e}")
            return None
    
    def _get_headers(self):
        """Get authorization headers for API requests"""
        token = self.get_access_token()
        return {
            'Authorization': f'Bearer {token}',
            'Content-Type': 'application/json'
        }
    
    def search(self, query, search_type='track', limit=20):
        """
        Search Spotify API
        
        Args:
            query: Search query string
            search_type: Type of search (track, artist, album, playlist)
            limit: Number of results to return
        
        Returns:
            List of search results
        """
        if not query:
            return []
        
        endpoint = f"{self.BASE_URL}/search"
        params = {
            'q': query,
            'type': search_type,
            'limit': limit,
            'market': 'US'
        }
        
        try:
            response = requests.get(endpoint, headers=self._get_headers(), params=params)
            response.raise_for_status()
            return response.json()
        except requests.exceptions.RequestException as e:
            print(f"Error searching Spotify: {e}")
            return {}
    
    def search_tracks(self, query, limit=20):
        """Search for tracks and save to database"""
        results = self.search(query, 'track', limit)
        tracks = []
        
        if 'tracks' in results and 'items' in results['tracks']:
            for item in results['tracks']['items']:
                track = self._save_track_from_api(item)
                if track:
                    tracks.append(track)
        
        return tracks
    
    def search_artists(self, query, limit=20):
        """Search for artists and save to database"""
        results = self.search(query, 'artist', limit)
        artists = []
        
        if 'artists' in results and 'items' in results['artists']:
            for item in results['artists']['items']:
                artist = self._save_artist_from_api(item)
                if artist:
                    artists.append(artist)
        
        return artists
    
    def search_albums(self, query, limit=20):
        """Search for albums and save to database"""
        results = self.search(query, 'album', limit)
        albums = []
        
        if 'albums' in results and 'items' in results['albums']:
            for item in results['albums']['items']:
                album = self._save_album_from_api(item)
                if album:
                    albums.append(album)
        
        return albums
    
    def _save_artist_from_api(self, api_data):
        """Save or update artist from Spotify API data"""
        try:
            artist, created = Artist.objects.update_or_create(
                spotify_id=api_data['id'],
                defaults={
                    'name': api_data['name'],
                    'image_url': api_data['images'][0]['url'] if api_data['images'] else None,
                    'genres': api_data.get('genres', []),
                    'popularity': api_data.get('popularity', 0)
                }
            )
            return artist
        except Exception as e:
            print(f"Error saving artist: {e}")
            return None
    
    def _save_album_from_api(self, api_data):
        """Save or update album from Spotify API data"""
        try:
            # Get or create artist first
            artist_data = api_data['artists'][0]
            artist, _ = Artist.objects.get_or_create(
                spotify_id=artist_data['id'],
                defaults={'name': artist_data['name']}
            )
            
            # Parse release date
            release_date = None
            if api_data.get('release_date'):
                try:
                    release_date = datetime.strptime(
                        api_data['release_date'], 
                        '%Y-%m-%d' if len(api_data['release_date']) == 10 else '%Y'
                    ).date()
                except ValueError:
                    pass
            
            album, created = Album.objects.update_or_create(
                spotify_id=api_data['id'],
                defaults={
                    'name': api_data['name'],
                    'artist': artist,
                    'release_date': release_date,
                    'image_url': api_data['images'][0]['url'] if api_data['images'] else None,
                    'total_tracks': api_data.get('total_tracks', 0),
                    'album_type': api_data.get('album_type', 'album')
                }
            )
            return album
        except Exception as e:
            print(f"Error saving album: {e}")
            return None
    
    def _save_track_from_api(self, api_data):
        """Save or update track from Spotify API data"""
        try:
            # Get or create artist
            artist_data = api_data['artists'][0]
            artist, _ = Artist.objects.get_or_create(
                spotify_id=artist_data['id'],
                defaults={'name': artist_data['name']}
            )
            
            # Get or create album
            album_data = api_data['album']
            album, _ = Album.objects.get_or_create(
                spotify_id=album_data['id'],
                defaults={
                    'name': album_data['name'],
                    'artist': artist,
                    'image_url': album_data['images'][0]['url'] if album_data['images'] else None
                }
            )
            
            # Create or update track
            track, created = Track.objects.update_or_create(
                spotify_id=api_data['id'],
                defaults={
                    'name': api_data['name'],
                    'artist': artist,
                    'album': album,
                    'duration_ms': api_data.get('duration_ms', 0),
                    'preview_url': api_data.get('preview_url'),
                    'track_number': api_data.get('track_number', 1),
                    'explicit': api_data.get('explicit', False),
                    'popularity': api_data.get('popularity', 0),
                    'isrc': api_data.get('external_ids', {}).get('isrc')
                }
            )
            return track
        except Exception as e:
            print(f"Error saving track: {e}")
            return None
    
    def get_track_details(self, track_id):
        """Get detailed information about a track"""
        endpoint = f"{self.BASE_URL}/tracks/{track_id}"
        
        try:
            response = requests.get(endpoint, headers=self._get_headers())
            response.raise_for_status()
            return response.json()
        except requests.exceptions.RequestException as e:
            print(f"Error getting track details: {e}")
            return None
    
    def get_recommendations(self, seed_tracks=None, seed_artists=None, limit=20):
        """Get track recommendations based on seeds"""
        endpoint = f"{self.BASE_URL}/recommendations"
        params = {'limit': limit}
        
        if seed_tracks:
            params['seed_tracks'] = ','.join(seed_tracks[:5])  # Max 5 seeds
        if seed_artists:
            params['seed_artists'] = ','.join(seed_artists[:5])
        
        try:
            response = requests.get(endpoint, headers=self._get_headers(), params=params)
            response.raise_for_status()
            return response.json()
        except requests.exceptions.RequestException as e:
            print(f"Error getting recommendations: {e}")
            return {}