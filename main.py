import os
import json
import time
import base64
import random
import asyncio
import datetime
from zoneinfo import ZoneInfo
import subprocess
import requests
import feedparser
import edge_tts
from google import genai
from google.genai import types

GEMINI_API_KEY = os.environ["GEMINI_API_KEY"].strip()
CF_ACCOUNT_ID = os.environ["CF_ACCOUNT_ID"].strip()
CF_API_TOKEN = os.environ["CF_API_TOKEN"].strip()
PIXABAY_API_KEY = os.environ["PIXABAY_API_KEY"].strip()
IG_USER_ID = os.environ["IG_USER_ID"].strip()
IG_ACCESS_TOKEN = os.environ["IG_ACCESS_TOKEN"].strip()

client = genai.Client(api_key=GEMINI_API_KEY)

ist_now = datetime.datetime.now(ZoneInfo("Asia/Kolkata"))
day_idx = ist_now.weekday()
news_context = ""

if day_idx in (0, 3):  # Mon, Thu
    category = "Property Knowledge & Hidden Builder Traps (RERA, 7/12 Utara, Carpet Area vs Super Built-up, Home Loan EMI hacks in Ahmedabad/Gandhinagar)"
elif day_idx in (2, 5):  # Wed, Sat
    rss_host = "news." + "google.com"
    rss_url = f"https://{rss_host}/rss/search?q=Ahmedabad+Gandhinagar+Real+Estate+Property+Gujarat&hl=en-IN&gl=IN&ceid=IN:en"
    feed = feedparser.parse(rss_url)
    headlines = [entry.title for entry in feed.entries[:5]]
    category = "Trending Real Estate News & Infrastructure Growth in Ahmedabad, Gandhinagar & GIFT City"
    news_context = "Verified Headlines:\n" + "\n".join(headlines) if headlines else "Focus on Ahmedabad & Gandhinagar real estate growth."
else:  # Tue, Fri, Sun
    category = "4BHK Luxury AI Home Walk-in Tour with Smart Buyer Knowledge"

prompt = f"""
You are Gujarat's #1 charming, trustworthy female real estate advisor in Ahmedabad & Gandhinagar.
Today's Theme: {category}
{news_context}

Create a 7-scene viral Instagram Reel (40-45 seconds total).
CRITICAL RULES:
- Language: Sweet, warm, natural, spoken Amdavadi/Gujarati (તળપદી અને મીઠી બોલચાલની ભાષા — e.g., "નમસ્કાર મિત્રો, અમદાવાદમાં ઘર લેતા પહેલા આ ખાસ જાણી લેજો"). Write proper phonetic Gujarati ("અમદાવાદ", "ગાંધીનગર", "ફ્લેટ").
- Length: STRICTLY 10 to 13 spoken words per scene so total video is 40-45 seconds.
- Mix "layout_type" dynamically across the 7 scenes:
  - Use "full_property" (4 scenes) when showing highways, buildings, 4BHK rooms, or exteriors full-screen.
  - Use "split_advisor" (3 scenes: Hook, Main Tip, Final CTA) where top half shows property & bottom half shows a handsome/beautiful young adult Indian professional in formal wear explaining in a modern office.

For each scene provide:
1. "gujarati_text": Sweet spoken Gujarati (10-13 words).
2. "screen_headline": 3-4 word bold English banner text (e.g., "SMART BUYER RULE", "SG HIGHWAY UPDATE").
3. "layout_type": Either "full_property" or "split_advisor".
4. "property_query": 2-3 word English query for real property/city video on Pixabay (e.g., "luxury modern apartment", "city highway aerial", "modern home interior").
5. "advisor_prompt": If split_advisor, realistic photo prompt of a handsome or beautiful young adult Indian real estate consultant in formal blazer speaking warmly with hand gestures in a bright modern Indian office, DSLR 8k photo, natural skin texture, looking at camera.

Also provide an engaging Instagram "caption" in Gujarati + English with hashtags (#AhmedabadRealEstate #Gandhinagar #4BHK #GujaratProperty #RealShree).

Return ONLY valid JSON:
{{
  "scenes": [
    {{"gujarati_text": "...", "screen_headline": "...", "layout_type": "split_advisor", "property_query": "...", "advisor_prompt": "..."}}
  ],
  "caption": "..."
}}
"""

models_to_try = ["gemini-3.5-flash-lite", "gemini-2.5-flash-lite"]
response = None
for m in models_to_try:
    for attempt in range(3):
        try:
            response = client.models.generate_content(
                model=m,
                contents=prompt,
                config=types.GenerateContentConfig(response_mime_type="application/json")
            )
            break
        except Exception as e:
            print(f"Model {m} busy, retrying...", e)
            time.sleep(10)
    if response:
        break

if not response or not response.text:
    raise RuntimeError("Gemini failed to generate script.")

data = json.loads(response.text.strip())
async def generate_sweet_voice(text, filename):
    comm = edge_tts.Communicate(text, "gu-IN-DhwaniNeural", rate="+3%", pitch="+2Hz")
    await comm.save(filename)

def generate_cf_image(img_prompt, filename):
    cf_host = "api." + "cloudflare.com"
    headers = {"Authorization": f"Bearer {CF_API_TOKEN}"}
    clean_p = img_prompt.replace("28-year-old", "young adult").replace("25-35", "young adult")[:450]
    url1 = f"https://{cf_host}/client/v4/accounts/{CF_ACCOUNT_ID}/ai/run/@cf/black-forest-labs/flux-1-schnell"
    res = requests.post(url1, headers=headers, json={"prompt": clean_p, "steps": 6}, timeout=60)
    if res.status_code == 200 and "result" in res.json():
        with open(filename, "wb") as f:
            f.write(base64.b64decode(res.json()["result"]["image"]))
        return True
    url2 = f"https://{cf_host}/client/v4/accounts/{CF_ACCOUNT_ID}/ai/run/@cf/stabilityai/stable-diffusion-xl-base-1.0"
    res2 = requests.post(url2, headers=headers, json={"prompt": clean_p, "width": 768, "height": 768}, timeout=60)
    if res2.status_code == 200:
        with open(filename, "wb") as f:
            f.write(res2.content)
        return True
    return False

def fetch_indian_advisor_media(adv_prompt, idx):
    pb_host = "pixabay." + "com"
    url = f"https://{pb_host}/api/videos/"
    for q in ["indian business woman talking office", "indian businessman speaking office", "indian corporate meeting talking"]:
        res = requests.get(url, params={"key": PIXABAY_API_KEY, "q": q, "per_page": 10}, timeout=30).json()
        hits = res.get("hits", [])
        if hits:
            vid = random.choice(hits)
            vid_url = vid["videos"]["medium"]["url"]
            vfile = f"adv_vid_{idx}.mp4"
            with requests.get(vid_url, stream=True, timeout=60) as r:
                r.raise_for_status()
                with open(vfile, "wb") as f:
                    for chunk in r.iter_content(chunk_size=8192):
                        f.write(chunk)
            return vfile, True
    ifile = f"adv_{idx}.jpg"
    ok = generate_cf_image(adv_prompt, ifile)
    return (ifile, False) if ok else ("", False)

def fetch_property_media(query, fallback_prompt, idx):
    pb_host = "pixabay." + "com"
    url = f"https://{pb_host}/api/videos/"
    res = requests.get(url, params={"key": PIXABAY_API_KEY, "q": query, "per_page": 10}, timeout=30).json()
    hits = res.get("hits", [])
    if hits:
        vid = random.choice(hits)
        vid_url = vid["videos"]["medium"]["url"]
        vfile = f"prop_vid_{idx}.mp4"
        with requests.get(vid_url, stream=True, timeout=60) as r:
            r.raise_for_status()
            with open(vfile, "wb") as f:
                for chunk in r.iter_content(chunk_size=8192):
                    f.write(chunk)
        return vfile, True
    ifile = f"prop_img_{idx}.jpg"
    if not generate_cf_image(fallback_prompt, ifile):
        raise RuntimeError(f"Failed to generate property image for scene {idx}")
    return ifile, False

def get_audio_duration(filename):
    cmd = ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "default=noprint_wrappers=1:nokey=1", filename]
    return float(subprocess.check_output(cmd).decode().strip())

clip_files = []
for i, scene in enumerate(data["scenes"]):
    audio_file = f"audio_{i}.mp3"
    clip_file = f"clip_{i}.mp4"

    asyncio.run(generate_sweet_voice(scene["gujarati_text"], audio_file))
    if not os.path.exists(audio_file):
        raise RuntimeError(f"Voice generation failed for scene {i}")
    duration = get_audio_duration(audio_file)
    frames = int(duration * 30)

    prop_path, prop_is_vid = fetch_property_media(
        scene["property_query"],
        f"Ultra-photorealistic modern luxury Indian architecture {scene['property_query']}, daylight, 8k, no text",
        i
    )
    banner_text = scene["screen_headline"].upper().replace(":", "").replace("'", "").replace('"', "")[:34]

    adv_path, adv_is_vid = ("", False)
    if scene.get("layout_type") == "split_advisor":
        adv_path, adv_is_vid = fetch_indian_advisor_media(
            scene.get("advisor_prompt") or "Young adult Indian female real estate advisor in formal blazer smiling and explaining in modern office, realistic DSLR portrait",
            i
        )

    if scene.get("layout_type") == "split_advisor" and adv_path and os.path.exists(adv_path):
        top_in = ["-stream_loop", "-1", "-i", prop_path] if prop_is_vid else ["-loop", "1", "-i", prop_path]
        bot_in = ["-stream_loop", "-1", "-i", adv_path] if adv_is_vid else ["-loop", "1", "-i", adv_path]
        top_f = "[0:v]fps=30,scale=1080:960:force_original_aspect_ratio=increase,crop=1080:960,setsar=1[top];" if prop_is_vid else f"[0:v]scale=1080:960:force_original_aspect_ratio=increase,crop=1080:960,zoompan=z='min(zoom+0.0015,1.2)':d={frames}:x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':s=1080x960:fps=30,setsar=1[top];"
        bot_f = "[1:v]fps=30,scale=1080:960:force_original_aspect_ratio=increase,crop=1080:960,setsar=1[bot];" if adv_is_vid else f"[1:v]scale=1080:960:force_original_aspect_ratio=increase,crop=1080:960,zoompan=z='1.04+0.02*sin(on/4)':d={frames}:x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':s=1080x960:fps=30,setsar=1[bot];"

        filter_complex = (
            f"{top_f}{bot_f}[top][bot]vstack=inputs=2,"
            f"drawbox=x=40:y=895:w=1000:h=130:color=black@0.85:t=fill,"
            f"drawtext=fontfile=/usr/share/fonts/truetype/noto/NotoSans-Bold.ttf:text='{banner_text}':fontcolor=yellow:fontsize=44:x=(w-text_w)/2:y=938,"
            f"fps=30,setsar=1,format=yuv420p[v]"
        )
        ffmpeg_cmd = ["ffmpeg", "-y"] + top_in + bot_in + [
            "-i", audio_file, "-filter_complex", filter_complex, "-map", "[v]", "-map", "2:a:0",
            "-c:v", "libx264", "-preset", "medium", "-crf", "19", "-r", "30",
            "-pix_fmt", "yuv420p", "-color_range", "tv", "-colorspace", "bt709",
            "-t", str(duration), "-c:a", "aac", "-b:a", "192k", "-ar", "44100", "-ac", "2", "-shortest", clip_file
        ]
    else:
        in_args = ["-stream_loop", "-1", "-i", prop_path] if prop_is_vid else ["-loop", "1", "-i", prop_path]
        zoom_part = "fps=30," if prop_is_vid else f"zoompan=z='min(zoom+0.0015,1.22)':d={frames}:x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':s=1080x1920:fps=30,"
        vf_str = (
            f"scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,{zoom_part}setsar=1,"
            f"drawbox=x=40:y=1420:w=1000:h=130:color=black@0.85:t=fill,"
            f"drawtext=fontfile=/usr/share/fonts/truetype/noto/NotoSans-Bold.ttf:text='{banner_text}':fontcolor=yellow:fontsize=44:x=(w-text_w)/2:y=1463,format=yuv420p"
        )
        ffmpeg_cmd = ["ffmpeg", "-y"] + in_args + [
            "-i", audio_file, "-map", "0:v:0", "-map", "1:a:0",
            "-vf", vf_str, "-c:v", "libx264", "-preset", "medium", "-crf", "19", "-r", "30",
            "-pix_fmt", "yuv420p", "-color_range", "tv", "-colorspace", "bt709",
            "-t", str(duration), "-c:a", "aac", "-b:a", "192k", "-ar", "44100", "-ac", "2", "-shortest", clip_file
        ]

    subprocess.run(ffmpeg_cmd, check=True)
    if not os.path.exists(clip_file):
        raise RuntimeError(f"Failed to create clip {clip_file}")
    clip_files.append(clip_file)
if not clip_files:
    raise RuntimeError("No clips generated to concatenate.")

with open("concat.txt", "w") as f:
    for cf in clip_files:
        f.write(f"file '{cf}'\n")

subprocess.run(["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", "concat.txt", "-c", "copy", "-movflags", "+faststart", "final_reel.mp4"], check=True)
if not os.path.exists("final_reel.mp4") or os.path.getsize("final_reel.mp4") == 0:
    raise RuntimeError("Concat failed: final_reel.mp4 was not created.")
print("Successfully created final_reel.mp4!")

def upload_video(filepath):
    gh_token = os.environ.get("GITHUB_TOKEN", "").strip()
    gh_repo = os.environ.get("GITHUB_REPOSITORY", "").strip()
    if not gh_token or not gh_repo:
        raise RuntimeError("Missing GITHUB_TOKEN or GITHUB_REPOSITORY.")
    tag_name = f"reel-{int(time.time())}"
    headers = {"Authorization": f"Bearer {gh_token}", "Accept": "application/vnd.github+json"}
    gh_host = "api." + "github.com"
    rel_res = requests.post(
        f"https://{gh_host}/repos/{gh_repo}/releases",
        headers=headers,
        json={"tag_name": tag_name, "name": tag_name, "prerelease": True},
        timeout=30
    ).json()
    if "upload_url" not in rel_res:
        raise RuntimeError(f"Failed to create GitHub Release: {rel_res}")
    upload_url = rel_res["upload_url"].split("{")[0]
    with open(filepath, "rb") as f:
        asset_res = requests.post(
            f"{upload_url}?name=final_reel.mp4",
            headers={**headers, "Content-Type": "video/mp4"},
            data=f,
            timeout=120
        ).json()
    dl_url = asset_res.get("browser_download_url", "")
    if not dl_url.startswith("https://"):
        raise RuntimeError(f"Failed to upload asset to GitHub Release: {asset_res}")
    return dl_url

video_url = upload_video("final_reel.mp4")
print("Public Video URL:", video_url)

ig_host = "graph." + ("instagram.com" if IG_ACCESS_TOKEN.startswith("IG") else "facebook.com")
ig_base = f"https://{ig_host}/v25.0/"

r1 = requests.post(
    f"{ig_base}{IG_USER_ID}/media",
    data={"media_type": "REELS", "video_url": video_url, "caption": data["caption"], "access_token": IG_ACCESS_TOKEN},
    timeout=60
).json()
print("Container Response:", r1)
if "id" not in r1:
    raise RuntimeError(f"Container error: {r1}")

creation_id = r1["id"]
is_finished = False
for attempt in range(60):
    time.sleep(10)
    status_res = requests.get(f"{ig_base}{creation_id}", params={"fields": "status_code,status", "access_token": IG_ACCESS_TOKEN}, timeout=30).json()
    print(f"Processing check {attempt + 1}/60:", status_res)
    if status_res.get("status_code") == "FINISHED":
        is_finished = True
        break
    if status_res.get("status_code") in ("ERROR", "EXPIRED"):
        raise RuntimeError(f"Processing failed: {status_res}")

if not is_finished:
    raise RuntimeError("Timed out waiting for FINISHED.")

r2 = requests.post(f"{ig_base}{IG_USER_ID}/media_publish", data={"creation_id": creation_id, "access_token": IG_ACCESS_TOKEN}, timeout=60).json()
print("Published Reel Response:", r2)
if "id" not in r2:
    raise RuntimeError(f"Publish failed: {r2}")
print("SUCCESS! Upgraded Reel is live on Instagram!")
