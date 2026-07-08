"""
Main Streamlit Application
Combines image analysis and song recommendations
"""

import os
import io
import json

import streamlit as st
from dotenv import load_dotenv
from PIL import Image

load_dotenv()

# Import custom modules
from image_analyzer import ImageAnalyzer
from song_recommender import SpotifyRecommender

# Page configuration
st.set_page_config(
    page_title="🎵 Image to Music Analyzer",
    page_icon="🎵",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS
st.markdown("""
    <style>
    .main-header {
        text-align: center;
        padding: 2rem 0;
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        color: white;
        border-radius: 10px;
        margin-bottom: 2rem;
    }
    .analysis-card {
        background-color: #f8f9fa;
        padding: 1.5rem;
        border-radius: 10px;
        border-left: 4px solid #667eea;
        margin: 1rem 0;
    }
    .song-card {
        background: white;
        border-radius: 10px;
        padding: 1rem;
        margin: 0.5rem 0;
        box-shadow: 0 2px 4px rgba(0,0,0,0.1);
        border: 1px solid #e0e0e0;
        transition: transform 0.2s;
    }
    .song-card:hover {
        transform: translateY(-2px);
        box-shadow: 0 4px 8px rgba(0,0,0,0.15);
    }
    .genre-tag {
        display: inline-block;
        background-color: #667eea;
        color: white;
        padding: 0.3rem 0.8rem;
        border-radius: 15px;
        margin: 0.2rem;
        font-size: 0.9rem;
    }
    .spotify-button {
        background-color: #1DB954;
        color: white;
        padding: 0.5rem 1rem;
        border-radius: 20px;
        text-decoration: none;
        display: inline-block;
        margin-top: 0.5rem;
    }
    </style>
""", unsafe_allow_html=True)

# Initialize session state
if 'analysis_result' not in st.session_state:
    st.session_state.analysis_result = None
if 'song_recommendations' not in st.session_state:
    st.session_state.song_recommendations = None
if 'music_params' not in st.session_state:
    st.session_state.music_params = None
if 'gemini_key' not in st.session_state:
    st.session_state.gemini_key = os.getenv("GEMINI_API_KEY", "").strip()
if 'spotify_client_id' not in st.session_state:
    st.session_state.spotify_client_id = os.getenv("SPOTIFY_CLIENT_ID", "").strip()
if 'spotify_client_secret' not in st.session_state:
    st.session_state.spotify_client_secret = os.getenv("SPOTIFY_CLIENT_SECRET", "").strip()

def display_analysis(analysis):
    """Display image analysis results"""
    
    col1, col2 = st.columns(2)
    
    with col1:
        st.markdown("### 🎭 Mood & Vibe")
        st.markdown(f"""
        <div class="analysis-card">
            <h4>Mood</h4>
            <p style="font-size: 1.2rem; color: #667eea;"><b>{analysis.get('mood', 'N/A')}</b></p>
            <h4>Vibe</h4>
            <p style="font-size: 1.1rem;">{analysis.get('vibe', 'N/A')}</p>
            <h4>Energy Level</h4>
            <p style="font-size: 1.1rem;">{analysis.get('energy_level', 'N/A').upper()}</p>
        </div>
        """, unsafe_allow_html=True)
        
        st.markdown("### 📍 Scene Details")
        st.markdown(f"""
        <div class="analysis-card">
            <h4>Main Subject</h4>
            <p>{analysis.get('main_subject', 'N/A')}</p>
            <h4>Setting</h4>
            <p>{analysis.get('setting', 'N/A')}</p>
            <h4>Activity</h4>
            <p>{analysis.get('activity', 'N/A')}</p>
            <h4>Time of Day</h4>
            <p>{analysis.get('time_of_day', 'N/A')}</p>
        </div>
        """, unsafe_allow_html=True)
    
    with col2:
        st.markdown("### 🎵 Music Profile")
        st.markdown(f"""
        <div class="analysis-card">
            <h4>Suggested Genres</h4>
            <p>
                {''.join([f'<span class="genre-tag">{genre}</span>' for genre in analysis.get('suggested_genres', [])])}
            </p>
            <h4>Emotional Tone</h4>
            <p style="font-size: 1.1rem;">{analysis.get('emotional_tone', 'N/A')}</p>
        </div>
        """, unsafe_allow_html=True)
        
        st.markdown("### 🎨 Dominant Colors")
        colors = analysis.get('dominant_colors', [])
        if colors:
            color_html = ""
            for color in colors:
                color_html += f'<div style="display:inline-block;width:40px;height:40px;background-color:{color};border-radius:5px;margin:0.2rem;border:2px solid #ddd;" title="{color}"></div>'
            st.markdown(f'<div style="margin-top: 1rem;">{color_html}</div>', unsafe_allow_html=True)
            st.markdown(f"**Colors:** {', '.join(colors)}")

def display_song_recommendations(songs):
    """Display song recommendations with album art and links"""
    
    if not songs:
        st.warning("No song recommendations found. Try analyzing another image!")
        return
    
    st.markdown("## 🎵 Recommended Songs")
    st.markdown(f"Found **{len(songs)}** songs that match your image vibe!")
    
    # Display songs in a grid
    for idx, song in enumerate(songs, 1):
        col1, col2 = st.columns([1, 3])
        
        with col1:
            if song.get('album_image'):
                st.image(song['album_image'], use_container_width=True)
            else:
                st.info("No image")
        
        with col2:
            st.markdown(f"### {idx}. {song['name']}")
            st.markdown(f"**Artist:** {song['artist_string']}")
            st.markdown(f"**Album:** {song.get('album', 'N/A')}")
            
            # Additional info row
            info_cols = st.columns(3)
            with info_cols[0]:
                if song.get('release_year'):
                    st.caption(f"📅 {song['release_year']}")
            with info_cols[1]:
                if song.get('explicit'):
                    st.caption("🔞 Explicit")
                else:
                    st.caption("✅ Clean")
            with info_cols[2]:
                if song.get('duration_ms'):
                    duration_min = song['duration_ms'] // 60000
                    duration_sec = (song['duration_ms'] % 60000) // 1000
                    st.caption(f"⏱️ {duration_min}:{duration_sec:02d}")
            
            # Popularity indicator
            popularity = song.get('popularity', 0)
            st.progress(popularity / 100, text=f"Popularity: {popularity}/100")
            
            # Links
            col_a, col_b = st.columns(2)
            with col_a:
                if song.get('spotify_url'):
                    st.markdown(f"[🎵 Open in Spotify]({song['spotify_url']})")
            
            with col_b:
                if song.get('preview_url'):
                    st.audio(song['preview_url'])
                else:
                    st.caption("No preview available")
        
        st.markdown("---")

# Sidebar for API configuration
with st.sidebar:
    st.header("⚙️ API Configuration")
    
    # Gemini API Key
    st.subheader("🤖 Google Gemini")
    gemini_key = st.text_input(
        "Gemini API Key",
        type="password",
        value=st.session_state.get('gemini_key', ''),
        help="Get from https://makersuite.google.com/app/apikey"
    )
    if gemini_key:
        st.session_state.gemini_key = gemini_key
    
    st.markdown("---")
    
    # Spotify API Keys
    st.subheader("🎵 Spotify API")
    spotify_client_id = st.text_input(
        "Client ID",
        type="password",
        value=st.session_state.get('spotify_client_id', ''),
        help="Get from https://developer.spotify.com/dashboard"
    )
    if spotify_client_id:
        st.session_state.spotify_client_id = spotify_client_id
    
    spotify_client_secret = st.text_input(
        "Client Secret",
        type="password",
        value=st.session_state.get('spotify_client_secret', ''),
        help="Get from https://developer.spotify.com/dashboard"
    )
    if spotify_client_secret:
        st.session_state.spotify_client_secret = spotify_client_secret
    
    st.markdown("---")
    
    # Settings
    st.subheader("⚙️ Settings")
    num_songs = st.slider("Number of songs", 5, 20, 10)
    
    st.markdown("---")
    
    # Advanced Filters
    st.subheader("🎛️ Advanced Filters")
    
    with st.expander("📅 Release Year", expanded=False):
        year_filter_enabled = st.checkbox("Enable year filter", value=False)
        if year_filter_enabled:
            current_year = 2025
            year_range = st.slider(
                "Release year range",
                1960, current_year,
                (2000, current_year),
                help="Filter songs by release year"
            )
        else:
            year_range = None
    
    with st.expander("🌍 Region/Market", expanded=False):
        region_filter_enabled = st.checkbox("Enable region filter", value=False)
        if region_filter_enabled:
            # Common markets
            markets = {
                "🇺🇸 United States": "US",
                "🇮🇳 India": "IN",
                "🇬🇧 United Kingdom": "GB",
                "🇨🇦 Canada": "CA",
                "🇦🇺 Australia": "AU",
                "🇩🇪 Germany": "DE",
                "🇫🇷 France": "FR",
                "🇯🇵 Japan": "JP",
                "🇰🇷 South Korea": "KR",
                "🇧🇷 Brazil": "BR",
                "🇲🇽 Mexico": "MX",
                "🇪🇸 Spain": "ES",
                "🇮🇹 Italy": "IT",
                "🇳🇱 Netherlands": "NL",
                "🇸🇪 Sweden": "SE",
            }
            selected_market = st.selectbox(
                "Select region",
                options=list(markets.keys()),
                help="Only show songs available in this region"
            )
            market_code = markets[selected_market]
        else:
            market_code = None
    
    with st.expander("🔞 Content Filters", expanded=False):
        explicit_filter = st.checkbox("Hide explicit content", value=False)
        
        min_popularity = st.slider(
            "Minimum popularity",
            0, 100, 0,
            help="Filter by song popularity (0-100)"
        )
    
    with st.expander("⏱️ Duration", expanded=False):
        duration_filter_enabled = st.checkbox("Enable duration filter", value=False)
        if duration_filter_enabled:
            duration_range = st.slider(
                "Song duration (minutes)",
                0.5, 10.0, (2.0, 5.0), 0.5,
                help="Filter songs by length"
            )
            min_duration_ms = int(duration_range[0] * 60 * 1000)
            max_duration_ms = int(duration_range[1] * 60 * 1000)
        else:
            min_duration_ms = None
            max_duration_ms = None
    
    # Build filters dictionary
    filters = {}
    if year_filter_enabled and year_range:
        filters['year_range'] = year_range
    if region_filter_enabled and market_code:
        filters['market'] = market_code
    if explicit_filter:
        filters['explicit'] = False
    if min_popularity > 0:
        filters['min_popularity'] = min_popularity
    if duration_filter_enabled:
        if min_duration_ms:
            filters['min_duration_ms'] = min_duration_ms
        if max_duration_ms:
            filters['max_duration_ms'] = max_duration_ms
    
    # Show active filters count
    if filters:
        st.info(f"✅ {len(filters)} filter(s) active")
    
    st.markdown("---")
    
    st.markdown("""
    ### 📖 How to Use
    1. Enter API keys above
    2. Upload an image
    3. Click 'Analyze Image'
    4. Get song recommendations!
    
    ### 🔑 Getting API Keys
    
    **Gemini:**
    - Visit [Google AI Studio](https://makersuite.google.com/app/apikey)
    - Click "Create API Key"
    
    **Spotify:**
    - Go to [Spotify Dashboard](https://developer.spotify.com/dashboard)
    - Create an app
    - Copy Client ID & Secret
    """)

# Main header
st.markdown("""
    <div class="main-header">
        <h1>🎵 Image to Music Analyzer</h1>
        <p>Upload an image and get personalized music recommendations!</p>
    </div>
""", unsafe_allow_html=True)

# Check API keys
has_gemini = bool(st.session_state.get('gemini_key'))
has_spotify = bool(st.session_state.get('spotify_client_id') and st.session_state.get('spotify_client_secret'))

if not has_gemini:
    st.warning("⚠️ Please enter your Gemini API key in the sidebar to analyze images.")

if not has_spotify:
    st.info("💡 Enter Spotify API credentials in the sidebar to get song recommendations.")

# Image upload section
tab1, tab2 = st.tabs(["📤 Upload Image", "🔗 Image URL"])

uploaded_image = None
image_to_analyze = None

with tab1:
    st.markdown("### Upload an Image")
    uploaded_file = st.file_uploader(
        "Choose an image file",
        type=['png', 'jpg', 'jpeg', 'gif', 'webp'],
        help="Supported formats: PNG, JPG, JPEG, GIF, WEBP"
    )
    
    if uploaded_file:
        uploaded_image = Image.open(uploaded_file)
        image_to_analyze = uploaded_image
        
        col1, col2, col3 = st.columns([1, 2, 1])
        with col2:
            st.image(uploaded_image, caption="Uploaded Image", use_container_width=True)

with tab2:
    st.markdown("### Or Use Image URL")
    image_url = st.text_input(
        "Enter image URL",
        placeholder="https://example.com/image.jpg"
    )
    
    if image_url:
        try:
            import requests
            response = requests.get(image_url, timeout=10)
            response.raise_for_status()
            url_image = Image.open(io.BytesIO(response.content))
            image_to_analyze = url_image
            
            col1, col2, col3 = st.columns([1, 2, 1])
            with col2:
                st.image(url_image, caption="Image from URL", use_container_width=True)
        except Exception as e:
            st.error(f"Failed to load image from URL: {str(e)}")

# Analyze button
if image_to_analyze and has_gemini:
    st.markdown("---")
    
    col1, col2, col3 = st.columns([1, 1, 1])
    with col2:
        analyze_button = st.button("🔍 Analyze Image & Get Songs", type="primary", use_container_width=True)
    
    if analyze_button:
        # Step 1: Analyze Image
        with st.spinner("🎨 Analyzing your image..."):
            analyzer = ImageAnalyzer(st.session_state.gemini_key)
            analysis = analyzer.analyze_image(image_to_analyze)
            
            if not analysis.get('success'):
                st.error(f"❌ {analysis.get('error', 'Analysis failed')}")
            else:
                st.session_state.analysis_result = analysis
                st.success("✅ Image analysis complete!")
                
                # Get music parameters
                music_params = analyzer.get_music_parameters(analysis)
                st.session_state.music_params = music_params
        
        # Step 2: Get Song Recommendations (if Spotify is configured)
        if has_spotify and st.session_state.analysis_result:
            with st.spinner("🎵 Finding perfect songs for your image..."):
                try:
                    recommender = SpotifyRecommender(
                        st.session_state.spotify_client_id,
                        st.session_state.spotify_client_secret
                    )
                    
                    # Pass filters to recommendations
                    songs = recommender.get_recommendations(
                        st.session_state.music_params,
                        limit=num_songs,
                        filters=filters if filters else None
                    )
                    
                    st.session_state.song_recommendations = songs
                    
                    if songs:
                        st.success(f"✅ Found {len(songs)} song recommendations!")
                    else:
                        st.warning("No songs found matching your filters. Try relaxing the filters!")
                
                except Exception as e:
                    st.error(f"Failed to get song recommendations: {str(e)}")

# Display results
if st.session_state.analysis_result:
    st.markdown("---")
    st.markdown("## 📊 Image Analysis Results")
    display_analysis(st.session_state.analysis_result)
    
    # Show music parameters in expander
    if st.session_state.music_params:
        with st.expander("🎼 Music Parameters (for nerds)"):
            st.json(st.session_state.music_params)
    
    # Download analysis button
    col1, col2, col3 = st.columns([1, 1, 1])
    with col2:
        st.download_button(
            label="💾 Download Analysis (JSON)",
            data=json.dumps(st.session_state.analysis_result, indent=2),
            file_name="image_analysis.json",
            mime="application/json",
            use_container_width=True
        )

# Display song recommendations
if st.session_state.song_recommendations:
    st.markdown("---")
    display_song_recommendations(st.session_state.song_recommendations)
    
    # Download songs list
    col1, col2, col3 = st.columns([1, 1, 1])
    with col2:
        songs_text = "\n".join([
            f"{i+1}. {song['name']} - {song['artist_string']}\n   {song.get('spotify_url', 'N/A')}"
            for i, song in enumerate(st.session_state.song_recommendations)
        ])
        
        st.download_button(
            label="📝 Download Song List",
            data=songs_text,
            file_name="song_recommendations.txt",
            mime="text/plain",
            use_container_width=True
        )

# Footer
st.markdown("---")
st.markdown("""
    <div style="text-align: center; color: #666; padding: 2rem 0;">
        <p>Made with ❤️ using Streamlit, Google Gemini, and Spotify API</p>
        <p style="font-size: 0.8rem;">Upload an image • Get AI analysis • Discover perfect music</p>
    </div>
""", unsafe_allow_html=True)