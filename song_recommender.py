"""
Song Recommender Module
Handles Spotify API integration for music recommendations
"""

import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry
import base64
from datetime import datetime, timedelta


class SpotifyRecommender:
    """Class to handle Spotify API integration"""
    
    def __init__(self, client_id, client_secret):
        """
        Initialize Spotify API client
        
        Args:
            client_id (str): Spotify Client ID
            client_secret (str): Spotify Client Secret
        """
        self.client_id = client_id
        self.client_secret = client_secret
        self.access_token = None
        self.token_expiry = None
        self.base_url = "https://api.spotify.com/v1"
        self.valid_genres = None  # Cache for valid genres
    
    def get_access_token(self):
        """
        Get Spotify access token using Client Credentials flow
        
        Returns:
            str: Access token or None if failed
        """
        
        # Check if token is still valid
        if self.access_token and self.token_expiry:
            if datetime.now() < self.token_expiry:
                return self.access_token
        
        # Request new token
        auth_url = "https://accounts.spotify.com/api/token"
        
        # Encode credentials
        auth_header = base64.b64encode(
            f"{self.client_id}:{self.client_secret}".encode()
        ).decode()
        
        headers = {
            "Authorization": f"Basic {auth_header}",
            "Content-Type": "application/x-www-form-urlencoded"
        }
        
        data = {
            "grant_type": "client_credentials"
        }
        
        try:
            response = requests.post(auth_url, headers=headers, data=data)
            response.raise_for_status()
            
            token_data = response.json()
            self.access_token = token_data.get('access_token')
            
            # Set expiry time (usually 3600 seconds)
            expires_in = token_data.get('expires_in', 3600)
            self.token_expiry = datetime.now() + timedelta(seconds=expires_in - 60)
            
            return self.access_token
        
        except Exception as e:
            print(f"Error getting access token: {e}")
            return None
    
    def search_tracks(self, query, limit=10, market=None):
        """
        Search for tracks on Spotify
        
        Args:
            query (str): Search query
            limit (int): Number of results to return
            market (str): Market/country code (e.g., 'US', 'IN')
            
        Returns:
            list: List of track objects
        """
        
        token = self.get_access_token()
        if not token:
            return []
        
        headers = {
            "Authorization": f"Bearer {token}"
        }
        
        params = {
            "q": query,
            "type": "track",
            "limit": limit
        }
        
        # Add market filter if specified
        if market:
            params["market"] = market
        
        try:
            response = requests.get(
                f"{self.base_url}/search",
                headers=headers,
                params=params
            )
            response.raise_for_status()
            
            data = response.json()
            tracks = data.get('tracks', {}).get('items', [])
            
            return self._format_tracks(tracks)
        
        except Exception as e:
            print(f"Error searching tracks: {e}")
            return []
    
    def get_recommendations(self, music_params, limit=10, filters=None):
        """
        Get song recommendations based on music parameters with advanced filters
        
        Args:
            music_params (dict): Music parameters from image analysis
            limit (int): Number of recommendations
            filters (dict): Additional filters (year, language, region, explicit, etc.)
            
        Returns:
            list: List of recommended tracks
        """
        
        token = self.get_access_token()
        if not token:
            return []
        
        headers = {
            "Authorization": f"Bearer {token}"
        }
        
        # Get seed genres (Spotify requires specific genre names)
        genres = music_params.get('genres', [])
        seed_genres = self._map_to_spotify_genres(genres)[:5]  # Max 5 seeds
        
        # Build recommendation parameters
        params = {
            "limit": 100,  # Get maximum (Spotify's max is 100)
            "seed_genres": ",".join(seed_genres) if seed_genres else "pop",
            "target_valence": music_params.get('valence', 0.5),
            "target_energy": music_params.get('energy', 0.5),
        }
        
        # NOTE: Do NOT add market to recommendations endpoint - it's not supported!
        
        # Add optional parameters if available
        if 'acousticness' in music_params:
            params['target_acousticness'] = music_params['acousticness']
        
        if 'danceability' in music_params:
            params['target_danceability'] = music_params['danceability']
        
        try:
            response = requests.get(
                f"{self.base_url}/recommendations",
                headers=headers,
                params=params
            )
            response.raise_for_status()
            
            data = response.json()
            tracks = data.get('tracks', [])
            
            print(f"Got {len(tracks)} tracks from Spotify before filtering")
            
            # Apply filters if provided
            if filters:
                tracks = self._apply_filters(tracks, filters)
                print(f"After filtering: {len(tracks)} tracks remain")
            
            # Format and limit results
            formatted_tracks = self._format_tracks(tracks)
            return formatted_tracks[:limit]
        
        except Exception as e:
            print(f"Error getting recommendations: {e}")
            # Fallback: search by mood/genre with filters
            return self._fallback_search(music_params, limit, filters)
    
    def _fallback_search(self, music_params, limit=10, filters=None):
        """
        Fallback method to search by mood and genre with filters
        
        Args:
            music_params (dict): Music parameters
            limit (int): Number of results
            filters (dict): Additional filters
            
        Returns:
            list: List of tracks
        """
        
        if not music_params or not isinstance(music_params, dict):
            return []
        
        if not isinstance(limit, int) or limit <= 0:
            limit = 10
        
        # Build search query from mood and genre
        genres = music_params.get('genres', ['pop'])
        mood = music_params.get('mood', '')
        vibe = music_params.get('vibe', '')
        
        # Create search query
        query_parts = []
        if genres and isinstance(genres, list) and len(genres) > 0:
            query_parts.append(str(genres[0]))
        if mood and isinstance(mood, str):
            mood_word = mood.split(',')[0].strip()  # Take first mood word
            if mood_word:
                query_parts.append(mood_word)
        if vibe and isinstance(vibe, str):
            vibe_word = vibe.split(',')[0].strip()  # Take first vibe word
            if vibe_word:
                query_parts.append(vibe_word)
        
        # Add year filter to search query if specified
        if filters and isinstance(filters, dict) and filters.get('year_range'):
            try:
                year_start, year_end = filters['year_range']
                query_parts.append(f"year:{year_start}-{year_end}")
            except (ValueError, TypeError):
                pass
        
        query = " ".join(query_parts) if query_parts else "popular"
        
        # Get market from filters
        market = filters.get('market') if filters else None
        
        # Search with larger limit to have more to filter
        search_limit = 50
        
        # Get raw tracks for filtering
        token = self.get_access_token()
        if not token:
            return []
        
        headers = {"Authorization": f"Bearer {token}"}
        params = {
            "q": query, 
            "type": "track", 
            "limit": search_limit
        }
        
        # Add market to search params
        if market:
            params['market'] = market
        
        try:
            response = requests.get(
                f"{self.base_url}/search", 
                headers=headers, 
                params=params
            )
            response.raise_for_status()
            raw_tracks = response.json().get('tracks', {}).get('items', [])
            
            print(f"Fallback search found {len(raw_tracks)} tracks before filtering")
            
            # Apply filters
            if filters and isinstance(filters, dict) and raw_tracks:
                raw_tracks = self._apply_filters(raw_tracks, filters)
                print(f"After filtering: {len(raw_tracks)} tracks remain")
            
            # Format and return
            formatted = self._format_tracks(raw_tracks)
            return formatted[:limit] if isinstance(formatted, list) else []
            
        except Exception as e:
            print(f"Error in fallback search: {e}")
            return []
    
    def _format_tracks(self, tracks):
        """
        Format track data for display
        
        Args:
            tracks (list): Raw track data from Spotify
            
        Returns:
            list: Formatted track objects
        """
        
        formatted_tracks = []
        
        for track in tracks:
            # Get release date and year
            release_date = track.get('album', {}).get('release_date', '')
            release_year = None
            if release_date and len(release_date) >= 4:
                try:
                    release_year = int(release_date[:4])
                except (ValueError, TypeError):
                    pass
            
            formatted_track = {
                'id': track.get('id'),
                'name': track.get('name'),
                'artists': [artist['name'] for artist in track.get('artists', [])],
                'artist_string': ', '.join([artist['name'] for artist in track.get('artists', [])]),
                'album': track.get('album', {}).get('name'),
                'album_image': track.get('album', {}).get('images', [{}])[0].get('url') if track.get('album', {}).get('images') else None,
                'preview_url': track.get('preview_url'),
                'spotify_url': track.get('external_urls', {}).get('spotify'),
                'duration_ms': track.get('duration_ms'),
                'popularity': track.get('popularity', 0),
                'release_date': release_date,
                'release_year': release_year,
                'explicit': track.get('explicit', False),
                'available_markets': track.get('available_markets', [])
            }
            formatted_tracks.append(formatted_track)
        
        return formatted_tracks
    
    def _apply_filters(self, tracks, filters):
        """
        Apply advanced filters to track list
        
        Args:
            tracks (list): Raw track data from Spotify
            filters (dict): Filter parameters
                - year_range: tuple (start_year, end_year)
                - explicit: bool (True to include, False to exclude)
                - min_popularity: int (0-100)
                - max_duration_ms: int (milliseconds)
                - min_duration_ms: int (milliseconds)
                - market: str (country code like 'US', 'IN', 'GB')
                
        Returns:
            list: Filtered tracks
        """
        
        if not filters or not isinstance(filters, dict):
            return tracks
        
        filtered = []
        skipped_reasons = {}  # Track why songs are being filtered out
        
        for track in tracks:
            skip = False
            skip_reason = None
            
            # Year filter
            if 'year_range' in filters and filters['year_range']:
                try:
                    year_start, year_end = filters['year_range']
                    release_date = track.get('album', {}).get('release_date', '')
                    if release_date and len(release_date) >= 4:
                        release_year = int(release_date[:4])
                        if not (year_start <= release_year <= year_end):
                            skip = True
                            skip_reason = f"year ({release_year} not in {year_start}-{year_end})"
                    else:
                        # If no release date, skip it
                        skip = True
                        skip_reason = "no release date"
                except (ValueError, TypeError, KeyError):
                    skip = True
                    skip_reason = "year parsing error"
            
            if skip:
                skipped_reasons[skip_reason] = skipped_reasons.get(skip_reason, 0) + 1
                continue
            
            # Explicit content filter
            if 'explicit' in filters and filters['explicit'] == False:
                if track.get('explicit', False):
                    skip_reason = "explicit content"
                    skipped_reasons[skip_reason] = skipped_reasons.get(skip_reason, 0) + 1
                    continue
            
            # Popularity filter
            if 'min_popularity' in filters and filters['min_popularity']:
                try:
                    popularity = track.get('popularity', 0)
                    if popularity < int(filters['min_popularity']):
                        skip_reason = f"low popularity ({popularity})"
                        skipped_reasons[skip_reason] = skipped_reasons.get(skip_reason, 0) + 1
                        continue
                except (ValueError, TypeError):
                    pass
            
            # Duration filters
            try:
                duration = int(track.get('duration_ms', 0))
                
                if 'max_duration_ms' in filters and filters['max_duration_ms']:
                    if duration > int(filters['max_duration_ms']):
                        skip_reason = f"too long ({duration/60000:.1f}min)"
                        skipped_reasons[skip_reason] = skipped_reasons.get(skip_reason, 0) + 1
                        continue
                
                if 'min_duration_ms' in filters and filters['min_duration_ms']:
                    if duration < int(filters['min_duration_ms']):
                        skip_reason = f"too short ({duration/60000:.1f}min)"
                        skipped_reasons[skip_reason] = skipped_reasons.get(skip_reason, 0) + 1
                        continue
            except (ValueError, TypeError):
                pass
            
            # Market/Region filter
            # Note: available_markets might be empty for some tracks
            if 'market' in filters and filters['market']:
                markets = track.get('available_markets', [])
                # If markets list exists and is not empty, check if our market is in it
                if isinstance(markets, list) and len(markets) > 0:
                    if filters['market'] not in markets:
                        skip_reason = f"not available in {filters['market']}"
                        skipped_reasons[skip_reason] = skipped_reasons.get(skip_reason, 0) + 1
                        continue
                # If markets is empty or None, it might mean the track is available everywhere
                # So we don't filter it out in that case
            
            # If all filters pass, add to results
            filtered.append(track)
        
        # Print filter statistics for debugging
        if skipped_reasons:
            print("Filter skip reasons:")
            for reason, count in skipped_reasons.items():
                print(f"  - {reason}: {count} tracks")
        
        return filtered
    
    def _map_to_spotify_genres(self, genres):
        """
        Map generic genres to Spotify's genre seeds
        
        Args:
            genres (list): List of genre names
            
        Returns:
            list: Mapped Spotify genre names
        """
        
        # Spotify genre mapping (only valid Spotify genre seeds)
        genre_map = {
            'pop': 'pop',
            'rock': 'rock',
            'hip-hop': 'hip-hop',
            'hip hop': 'hip-hop',
            'rap': 'hip-hop',
            'jazz': 'jazz',
            'classical': 'classical',
            'electronic': 'electronic',
            'edm': 'edm',
            'dance': 'dance',
            'indie': 'indie',
            'indie pop': 'indie-pop',
            'alternative': 'alt-rock',
            'r&b': 'r-n-b',
            'rnb': 'r-n-b',
            'soul': 'soul',
            'folk': 'folk',
            'country': 'country',
            'blues': 'blues',
            'reggae': 'reggae',
            'metal': 'metal',
            'punk': 'punk',
            'acoustic': 'acoustic',
            'lo-fi': 'chill',
            'lofi': 'chill',
            'chill': 'chill',
            'ambient': 'ambient',
            'house': 'house',
            'techno': 'techno',
            'trap': 'hip-hop',
            'latin': 'latin',
            'k-pop': 'k-pop',
            'kpop': 'k-pop',
            'bollywood': 'indian',
            'disco': 'disco',
            'funk': 'funk',
            'workout': 'work-out',
            'workout mixes': 'work-out',
            'fitness': 'work-out',
            'gym': 'work-out',
            'party': 'party',
            'sleep': 'sleep',
            'study': 'study',
            'romance': 'romance',
            'sad': 'sad',
            'happy': 'happy'
        }
        
        mapped_genres = []
        for genre in genres:
            genre_lower = genre.lower().strip()
            # Try exact match first
            if genre_lower in genre_map:
                mapped = genre_map[genre_lower]
                if mapped not in mapped_genres:
                    mapped_genres.append(mapped)
            # Try partial match
            else:
                for key, value in genre_map.items():
                    if key in genre_lower or genre_lower in key:
                        if value not in mapped_genres:
                            mapped_genres.append(value)
                        break
        
        # If no genres mapped, return default
        return mapped_genres if mapped_genres else ['pop']
    
    def get_available_genres(self):
        """
        Get list of available genre seeds from Spotify
        
        Returns:
            list: Available genres
        """
        
        token = self.get_access_token()
        if not token:
            return []
        
        headers = {
            "Authorization": f"Bearer {token}"
        }
        
        try:
            response = requests.get(
                f"{self.base_url}/recommendations/available-genre-seeds",
                headers=headers
            )
            response.raise_for_status()
            
            data = response.json()
            return data.get('genres', [])
        
        except Exception as e:
            print(f"Error getting available genres: {e}")
            return []


# Utility function for easy import
def get_song_recommendations(music_params, client_id, client_secret, limit=10, filters=None):
    """
    Quick function to get song recommendations
    
    Args:
        music_params (dict): Music parameters from image analysis
        client_id (str): Spotify Client ID
        client_secret (str): Spotify Client Secret
        limit (int): Number of recommendations
        filters (dict): Additional filters
        
    Returns:
        list: Recommended tracks
    """
    recommender = SpotifyRecommender(client_id, client_secret)
    return recommender.get_recommendations(music_params, limit, filters)