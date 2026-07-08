"""
Image Analysis Module
Handles image analysis using Google Gemini API
"""

import google.generativeai as genai
from PIL import Image
import json
import io


class ImageAnalyzer:
    """Class to handle image analysis with Gemini API"""
    
    def __init__(self, api_key):
        """
        Initialize the ImageAnalyzer with Gemini API key
        
        Args:
            api_key (str): Google Gemini API key
        """
        self.api_key = api_key
        genai.configure(api_key=api_key)
        self.model = genai.GenerativeModel('gemini-2.0-flash-exp')
    
    def analyze_image(self, image):
        """
        Analyze an image and return structured data
        
        Args:
            image: PIL Image object or image path
            
        Returns:
            dict: Analysis results containing mood, vibe, genres, etc.
            None: If analysis fails
        """
        
        prompt = """
        Analyze this image in detail and provide a JSON response with the following structure:
        {
            "main_subject": "brief description of the main subject/scene",
            "mood": "primary emotion/feeling (e.g., happy, sad, energetic, calm, romantic, melancholic)",
            "setting": "location/environment (e.g., beach, city, indoor, nature, gym)",
            "dominant_colors": ["list", "of", "main", "colors"],
            "activity": "what's happening in the image",
            "time_of_day": "morning/afternoon/evening/night or unknown",
            "vibe": "overall atmosphere in 2-3 words",
            "suggested_genres": ["list", "of", "music", "genres"],
            "energy_level": "low/medium/high/very high",
            "emotional_tone": "describe the emotional feeling"
        }
        
        Be specific and accurate. Focus on elements that would help recommend appropriate music.
        Respond ONLY with valid JSON, no additional text.
        """
        
        try:
            # Generate content with Gemini
            response = self.model.generate_content([prompt, image])
            
            # Extract and clean response
            response_text = response.text.strip()
            
            # Remove markdown code blocks if present
            if response_text.startswith('```json'):
                response_text = response_text.split('```json')[1].split('```')[0].strip()
            elif response_text.startswith('```'):
                response_text = response_text.split('```')[1].split('```')[0].strip()
            
            # Parse JSON
            analysis = json.loads(response_text)
            
            # Add metadata
            analysis['success'] = True
            analysis['error'] = None
            
            return analysis
        
        except json.JSONDecodeError as e:
            print(f"JSON parsing error: {e}")
            return {
                "success": False,
                "error": f"Failed to parse response: {str(e)}",
                "raw_response": response_text if 'response_text' in locals() else None
            }
        
        except Exception as e:
            print(f"Error analyzing image: {e}")
            return {
                "success": False,
                "error": str(e)
            }
    
    def analyze_from_url(self, image_url):
        """
        Analyze an image from URL
        
        Args:
            image_url (str): URL of the image
            
        Returns:
            dict: Analysis results
        """
        try:
            import requests
            
            # Download image
            response = requests.get(image_url, timeout=10)
            response.raise_for_status()
            
            # Open as PIL Image
            image = Image.open(io.BytesIO(response.content))
            
            # Analyze
            return self.analyze_image(image)
        
        except Exception as e:
            return {
                "success": False,
                "error": f"Failed to load image from URL: {str(e)}"
            }
    
    def get_music_parameters(self, analysis):
        """
        Convert image analysis to music parameters for recommendation
        
        Args:
            analysis (dict): Image analysis results
            
        Returns:
            dict: Music parameters (valence, energy, genres, etc.)
        """
        
        if not analysis or not analysis.get('success'):
            return None
        
        # Map energy levels to numeric values
        energy_map = {
            'low': 0.3,
            'medium': 0.5,
            'high': 0.7,
            'very high': 0.9
        }
        
        # Map moods to valence (happiness)
        mood = analysis.get('mood', '').lower()
        
        # Determine valence based on mood
        if any(word in mood for word in ['happy', 'joyful', 'excited', 'cheerful']):
            valence = 0.8
        elif any(word in mood for word in ['sad', 'melancholic', 'depressed', 'gloomy']):
            valence = 0.2
        elif any(word in mood for word in ['calm', 'peaceful', 'serene', 'relaxed']):
            valence = 0.5
        elif any(word in mood for word in ['energetic', 'intense', 'powerful']):
            valence = 0.7
        elif any(word in mood for word in ['romantic', 'loving', 'tender']):
            valence = 0.6
        else:
            valence = 0.5  # neutral
        
        # Get energy level
        energy_level = analysis.get('energy_level', 'medium').lower()
        energy = energy_map.get(energy_level, 0.5)
        
        # Get genres
        genres = analysis.get('suggested_genres', ['pop'])
        
        # Additional parameters
        music_params = {
            'genres': genres,
            'valence': valence,  # Happiness (0.0 to 1.0)
            'energy': energy,  # Energy (0.0 to 1.0)
            'mood': analysis.get('mood', ''),
            'vibe': analysis.get('vibe', ''),
            'emotional_tone': analysis.get('emotional_tone', ''),
            'setting': analysis.get('setting', ''),
            'activity': analysis.get('activity', '')
        }
        
        # Add acousticness based on setting
        setting = analysis.get('setting', '').lower()
        if any(word in setting for word in ['nature', 'beach', 'outdoor', 'forest']):
            music_params['acousticness'] = 0.7
        elif any(word in setting for word in ['gym', 'club', 'party']):
            music_params['acousticness'] = 0.2
        else:
            music_params['acousticness'] = 0.5
        
        # Add danceability based on activity
        activity = analysis.get('activity', '').lower()
        if any(word in activity for word in ['dancing', 'party', 'celebration']):
            music_params['danceability'] = 0.8
        elif any(word in activity for word in ['workout', 'exercise', 'running']):
            music_params['danceability'] = 0.7
        elif any(word in activity for word in ['relaxing', 'reading', 'meditation']):
            music_params['danceability'] = 0.3
        else:
            music_params['danceability'] = 0.5
        
        return music_params


# Utility functions for easy import
def analyze_image(image, api_key):
    """
    Quick function to analyze an image
    
    Args:
        image: PIL Image object
        api_key: Gemini API key
        
    Returns:
        dict: Analysis results
    """
    analyzer = ImageAnalyzer(api_key)
    return analyzer.analyze_image(image)


def analyze_image_url(image_url, api_key):
    """
    Quick function to analyze an image from URL
    
    Args:
        image_url: URL of the image
        api_key: Gemini API key
        
    Returns:
        dict: Analysis results
    """
    analyzer = ImageAnalyzer(api_key)
    return analyzer.analyze_from_url(image_url)