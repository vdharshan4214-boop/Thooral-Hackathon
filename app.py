import streamlit as st
import folium
from streamlit_folium import st_folium
import requests
import spacy
from geopy.geocoders import Nominatim
import random
import pandas as pd

# --------------------------------
# PAGE CONFIG
# --------------------------------
st.set_page_config(page_title="Disaster Intelligence Dashboard", layout="wide")
st.title("🌍 AI Disaster Intelligence Dashboard")

# --------------------------------
# LOAD NLP
# --------------------------------
nlp = spacy.load("en_core_web_sm")

# --------------------------------
# API KEY (PUT YOUR KEY HERE)
# --------------------------------
API_KEY = "aa359cbae9094f789e46e2a80875f3ff"

# --------------------------------
# DISASTER KEYWORDS
# --------------------------------
DISASTER_KEYWORDS = [
    "flood", "cyclone", "earthquake",
    "wildfire", "landslide",
    "storm", "tsunami", "disaster"
]

geolocator = Nominatim(user_agent="disaster_dashboard")

# --------------------------------
# FETCH NEWSAPI
# --------------------------------
def fetch_news():
    url = (
        f"https://newsapi.org/v2/everything?"
        f"q=flood OR cyclone OR earthquake OR storm"
        f"&sortBy=publishedAt"
        f"&language=en"
        f"&pageSize=10"
        f"&apiKey={API_KEY}"
    )

    try:
        response = requests.get(url)
        data = response.json()

        if data.get("status") != "ok":
            return []

        return [{"title": a["title"], "source": a["source"]["name"]} for a in data["articles"]]

    except:
        return []

# --------------------------------
# FETCH REDDIT
# --------------------------------
def fetch_reddit():
    url = "https://www.reddit.com/search.json?q=flood OR cyclone OR earthquake&limit=10"
    headers = {"User-agent": "disaster-dashboard"}

    try:
        response = requests.get(url, headers=headers)
        data = response.json()

        posts = []
        for item in data["data"]["children"]:
            posts.append({
                "title": item["data"]["title"],
                "source": "Reddit"
            })

        return posts

    except:
        return []

# --------------------------------
# FILTER DISASTER
# --------------------------------
def is_disaster(text):
    text = text.lower()
    return any(word in text for word in DISASTER_KEYWORDS)

# --------------------------------
# EXTRACT LOCATION
# --------------------------------
def extract_location(text):
    doc = nlp(text)

    for ent in doc.ents:
        if ent.label_ in ["GPE", "LOC"]:
            try:
                location = geolocator.geocode(ent.text)
                if location:
                    return location.latitude, location.longitude, ent.text
            except:
                continue

    return None, None, None

# --------------------------------
# SESSION STATE
# --------------------------------
if "events" not in st.session_state:
    st.session_state.events = []

# --------------------------------
# BUTTONS
# --------------------------------
col1, col2 = st.columns(2)

with col1:
    fetch_btn = st.button("🔄 Fetch Live Data")

with col2:
    demo_btn = st.button("🧪 Add Demo Data")

# --------------------------------
# FETCH LIVE DATA
# --------------------------------
if fetch_btn:
    st.session_state.events = []
    st.info("Fetching & Processing...")

    news = fetch_news()
    reddit = fetch_reddit()

    combined = news + reddit

    for item in combined:
        title = item["title"]

        if is_disaster(title):
            lat, lon, place = extract_location(title)

            if lat:
                st.session_state.events.append({
                    "title": title,
                    "city": place,
                    "lat": lat,
                    "lon": lon,
                    "severity": random.randint(5, 10),
                    "source": item["source"]
                })

# --------------------------------
# DEMO DATA (FOR TESTING)
# --------------------------------
if demo_btn:
    st.session_state.events = [
        {"title": "Major Flood in Chennai",
         "city": "Chennai",
         "lat": 13.0827,
         "lon": 80.2707,
         "severity": 9,
         "source": "Demo"},
        {"title": "Earthquake in Delhi",
         "city": "Delhi",
         "lat": 28.7041,
         "lon": 77.1025,
         "severity": 7,
         "source": "Demo"}
    ]

# --------------------------------
# MAP
# --------------------------------
st.subheader("🗺 Live Disaster Map")

m = folium.Map(location=[20, 78], zoom_start=3)

for event in st.session_state.events:
    color = "red" if event["severity"] >= 8 else "blue"

    popup = f"""
    <b>{event['title']}</b><br>
    Location: {event['city']}<br>
    Severity: {event['severity']}<br>
    Source: {event['source']}
    """

    folium.Marker(
        location=[event["lat"], event["lon"]],
        popup=popup,
        icon=folium.Icon(color=color)
    ).add_to(m)

st_folium(m, width=1200, height=500)

# --------------------------------
# DASHBOARD TABLE
# --------------------------------
if st.session_state.events:
    df = pd.DataFrame(st.session_state.events)
    st.subheader("📊 Event Summary Table")
    st.dataframe(df)
