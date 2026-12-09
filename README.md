# 📰 AI News Summarizer

Streamlit app that fetches live news from NewsAPI and summarizes each article into 3 bullet points using Google Gemini.

## Features
- Choose a source (BBC, Times of India, The Hindu, Indian Express, Hindustan Times, any, or custom domain)
- Topic search with adjustable article count
- 3-point AI summaries with retry and exponential backoff
- Download the briefing as a text file

## Run locally
```bash
git clone https://github.com/<your-username>/news-summarizer.git
cd news-summarizer
pip install -r requirements.txt
cp .streamlit/secrets.toml.example .streamlit/secrets.toml
streamlit run app.py
```

## Deploy free
1. Push this repo to GitHub
2. Go to share.streamlit.io and click New app
3. Select the repo, branch `main`, file `app.py`
4. Under Advanced settings > Secrets, paste:
```toml
GEMINI_API_KEY = "..."
NEWSAPI_KEY = "..."
```
5. Deploy and add the live URL to this README

## Tech
Python, Streamlit, Google Gemini API, NewsAPI
