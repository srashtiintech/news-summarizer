import os
import time
import requests
import streamlit as st
from datetime import date

from google import genai
from google.genai import types

MODEL = "gemini-3.6-flash"

SOURCES = {
    "BBC": "bbc.com",
    "Times of India": "timesofindia.indiatimes.com",
    "The Hindu": "thehindu.com",
    "Indian Express": "indianexpress.com",
    "Hindustan Times": "hindustantimes.com",
    "Any Source": None,
    "Custom Website": "custom",
}

st.set_page_config(page_title="AI News Summarizer", page_icon="📰", layout="centered")


def get_secret(name):
    try:
        return st.secrets[name]
    except Exception:
        return os.getenv(name)


GEMINI_API_KEY = get_secret("GEMINI_API_KEY")
NEWSAPI_KEY = get_secret("NEWSAPI_KEY")


@st.cache_resource
def get_client(api_key):
    return genai.Client(api_key=api_key)


def get_news(topic, domain, count, news_api_key):
    url = "https://newsapi.org/v2/everything"
    params = {
        "q": topic,
        "language": "en",
        "sortBy": "publishedAt",
        "pageSize": count,
        "apiKey": news_api_key,
    }
    if domain:
        params["domains"] = domain

    try:
        response = requests.get(url, params=params, timeout=10)
        response.raise_for_status()
        data = response.json()
    except requests.exceptions.Timeout:
        st.error("NewsAPI request timed out")
        return []
    except requests.exceptions.RequestException as e:
        st.error(f"Could not reach NewsAPI: {e}")
        return []

    if data.get("status") != "ok":
        st.error(f"NewsAPI error: {data.get('message', 'unknown error')}")
        return []

    articles = data.get("articles", [])
    usable = []
    for a in articles:
        title = a.get("title")
        description = a.get("description")
        if not title or title == "[Removed]" or not description:
            continue
        usable.append(a)

    skipped = len(articles) - len(usable)
    if skipped > 0:
        st.caption(f"Skipped {skipped} incomplete articles")
    return usable


def summarize_article(client, title, description):
    prompt = f"""

    Summarize this news article in exactly 3 short bullet points.
    Make the points simple and easy to understand
    Start each point with a dash.

    Headline:
    {title}

    Description:
    {description}

    """

    for attempt in range(5):
        try:
            response = client.models.generate_content(
                model=MODEL,
                contents=prompt,
                config=types.GenerateContentConfig(temperature=0.3),
            )
            return response.text.strip()
        except Exception:
            time.sleep(2 ** attempt)

    return "Summary Unavailable"


st.title("📰 AI Morning News Briefing")
st.caption("Fetch live headlines and get 3-point AI summaries powered by Gemini.")

with st.sidebar:
    st.header("Settings")
    source_label = st.selectbox("News source", list(SOURCES.keys()), index=5)
    DOMAIN = SOURCES[source_label]
    if DOMAIN == "custom":
        DOMAIN = st.text_input("Website domain", placeholder="reuters.com").strip() or None
    COUNT = st.slider("Number of articles", 1, 10, 3)

TOPIC = st.text_input("Topic", placeholder="e.g. artificial intelligence, cricket, economy").strip()

if st.button("Generate Briefing", type="primary", use_container_width=True):
    if not GEMINI_API_KEY or not NEWSAPI_KEY:
        st.error("Missing API keys. Add GEMINI_API_KEY and NEWSAPI_KEY in secrets.")
        st.stop()
    if not TOPIC:
        st.warning("Please enter a topic.")
        st.stop()

    client = get_client(GEMINI_API_KEY)

    with st.spinner("Fetching articles..."):
        articles = get_news(TOPIC, DOMAIN, COUNT, NEWSAPI_KEY)

    if not articles:
        st.info("No articles found. Try a different topic or choose 'Any Source'.")
        st.stop()

    today = date.today().strftime("%d %B %Y")
    briefing = "===================================\n"
    briefing += "      AI Morning News Briefing\n"
    briefing += "===================================\n"
    briefing += f"Date: {today}\nTopic: {TOPIC}\nSource: {DOMAIN if DOMAIN else 'All Sources'}\n\n"

    st.subheader(f"{TOPIC.title()} · {today}")
    progress = st.progress(0.0)

    for i, article in enumerate(articles, 1):
        title = article["title"]
        description = article["description"]
        url = article["url"]
        publisher = (article.get("source") or {}).get("name", "")

        with st.spinner(f"Summarizing article {i}/{len(articles)}..."):
            summary = summarize_article(client, title, description)

        with st.container(border=True):
            st.markdown(f"**{i}. {title}**")
            if publisher:
                st.caption(publisher)
            st.markdown(summary)
            st.markdown(f"[Read full article]({url})")

        briefing += f"{i}.{title}\n" + "-" * 60 + "\n" + summary + "\n" + f"Source:{url}\n\n"
        progress.progress(i / len(articles))

    st.download_button(
        "Download briefing (.txt)",
        data=briefing,
        file_name=f"briefing_{date.today().strftime('%Y-%m-%d')}.txt",
        mime="text/plain",
        use_container_width=True,
    )
