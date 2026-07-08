# Song Recommend

An image-to-music Streamlit app that analyzes an uploaded image with Google Gemini and generates Spotify song recommendations based on the detected mood, vibe, and setting.

## Features
- Upload an image or use an image URL
- Analyze the image with Gemini
- Convert the analysis into music parameters
- Retrieve Spotify song recommendations
- Apply optional filters such as year, popularity, region, and duration

## Requirements
- Python 3.10+
- A Google Gemini API key
- A Spotify developer app with Client ID and Client Secret

## Setup
1. Clone the repository and change into the project folder.
2. Create and activate a virtual environment (optional but recommended).
3. Install dependencies:

```bash
pip install -r requirements.txt
```

4. Create a `.env` file based on `.env.example` and add your credentials:

```env
GEMINI_API_KEY=your_gemini_api_key_here
SPOTIFY_CLIENT_ID=your_spotify_client_id_here
SPOTIFY_CLIENT_SECRET=your_spotify_client_secret_here
```

## Run the app

```bash
streamlit run main.py
```

Then open the local URL shown in the terminal.

## Notes
- The app reads API keys from `.env` automatically.
- Keep your `.env` file private and do not commit it.
- The repository already ignores `.env` and other local secrets via `.gitignore`.
