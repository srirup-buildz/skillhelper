"""Fetch top YouTube videos (views, likes) for every skill in index.html and save playlists.json.
Needs only Python 3 and the environment variable YOUTUBE_API_KEY."""
import os, re, json, datetime, urllib.request, urllib.parse

KEY = os.environ["YOUTUBE_API_KEY"]
API = "https://www.googleapis.com/youtube/v3/"
LANGS = {"en": "", "hi": " in hindi"}

def call(endpoint, **params):
    params["key"] = KEY
    with urllib.request.urlopen(API + endpoint + "?" + urllib.parse.urlencode(params), timeout=30) as r:
        return json.load(r)

def duration(iso):
    m = re.match(r"PT(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?", iso or "")
    h, mi = int(m.group(1) or 0), int(m.group(2) or 0)
    return f"{h}h {mi:02d}m" if h else f"{mi}m"

# Read skill ids and names straight from index.html so the two never drift apart
html = open("index.html", encoding="utf-8").read()
skills = dict(re.findall(r"^\s*(\w+):\s*\['([^']+)'", html, re.M))

out = {"updated": datetime.date.today().isoformat(), "skills": {}}
for sid, name in skills.items():
    out["skills"][sid] = {}
    for lang, suffix in LANGS.items():
        try:
            found = call("search", part="snippet", type="video", maxResults=15, videoDuration="long",
                         relevanceLanguage=lang, q=f"{name} full course{suffix}")
            ids = ",".join(i["id"]["videoId"] for i in found.get("items", []))
            if not ids:
                continue
            vids = call("videos", part="snippet,statistics,contentDetails", id=ids)["items"]
            rows = [{"id": v["id"], "title": v["snippet"]["title"], "channel": v["snippet"]["channelTitle"],
                     "views": int(v["statistics"].get("viewCount", 0)), "likes": int(v["statistics"].get("likeCount", 0)),
                     "dur": duration(v["contentDetails"]["duration"]), "published": v["snippet"]["publishedAt"][:10]} for v in vids]
            out["skills"][sid][lang] = sorted(rows, key=lambda r: r["views"], reverse=True)[:8]
            print("ok", sid, lang, len(out["skills"][sid][lang]))
        except Exception as e:
            print("skip", sid, lang, e)

with open("playlists.json", "w", encoding="utf-8") as f:
    json.dump(out, f, ensure_ascii=False, indent=1)
