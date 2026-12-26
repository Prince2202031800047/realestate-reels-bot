import os
import json
import time
import base64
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
IG_USER_ID = os.environ["IG_USER_ID"].strip()
IG_ACCESS_TOKEN = os.environ["IG_ACCESS_TOKEN"].strip()

client = genai.Client(api_key=GEMINI_API_KEY)

# 1. Exact IST Timezone
ist_now = datetime.datetime.now(ZoneInfo("Asia/Kolkata"))
day_idx = ist_now.weekday()  # 0=Mon, 6=Sun
news_context = ""

if day_idx in (0, 3):  # Mon, Thu
    category = "Property Knowledge & Hidden Builder Traps (RERA, 7/12 Utara, Carpet Area vs Super Built-up, Home Loan EMI hacks in Ahmedabad/Gandhinagar)"
    scene_instruction = """
    Create 7 high-energy, entertaining scenes (40-45 seconds total):
    - Scene 1 (Scroll-Stopping Hook): Funny yet shocking reality check for home buyers in Ahmedabad/Gandhinagar.
    - Scene 2 (Common Mistake): Relatable humorous example of how buyers get fooled by sample house brochures.
    - Scene 3 (Secret #1): Practical legal/RERA check buyers always miss.
    - Scene 4 (Secret #2): Smart carpet area or loading calculation hack.
    - Scene 5 (Secret #3): Home loan / hidden charges saving trick.
    - Scene 6 (Pro Buyer Rule): Golden rule before signing the booking form.
    - Scene 7 (Viral CTA): Ask a fun question to spark comments & tell them to share with a friend.
    """
elif day_idx in (2, 5):  # Wed, Sat
    rss_host = "news." + "google.com"
    rss_url = f"https://{rss_host}/rss/search?q=Ahmedabad+Gandhinagar+Real+Estate+Property+Gujarat&hl=en-IN&gl=IN&ceid=IN:en"
    feed = feedparser.parse(rss_url)
    headlines = [entry.title for entry in feed.entries[:5]]
    if headlines:
        category = "Trending Real Estate News, Metro, Bullet Train & GIFT City Impact in Gujarat"
        news_context = "Real Verified Headlines (Do NOT invent fake news, strictly base on these):\n" + "\n".join(headlines)
    else:
        category = "Evergreen Gujarat Real Estate Growth Trends (SG Highway, GIFT City, Bopal, Gota)"
        news_context = "Focus on verified long-term infrastructure growth corridors in Ahmedabad & Gandhinagar."
    scene_instruction = """
    Create 7 high-energy scenes (40-45 seconds total):
    - Scene 1 (Breaking Trend Hook): Curiosity-driven hook about Gujarat/Ahmedabad/Gandhinagar real estate.
    - Scene 2 (What Is Happening): Explain the update in super simple, witty Gujarati.
    - Scene 3 (Area Boom #1): How SG Highway / Shilaj / Bopal / Gota is impacted.
    - Scene 4 (Area Boom #2): GIFT City / Gandhinagar / Ring Road infrastructure impact.
    - Scene 5 (Price Reality Check): Practical reality check for buyers.
    - Scene 6 (Smart Action Plan): Actionable advice for middle-class buyers & investors.
    - Scene 7 (Viral CTA): Ask viewers their opinion in comments ("Tamaru su manvu chhe? Comment karo!") & follow.
    """
else:  # Tue, Fri, Sun
    category = "4BHK Luxury AI Home Walk-in Tour with Smart Buyer Knowledge"
    scene_instruction = """
    Create an 8-scene walkthrough (40-45 seconds total) of a luxury 4BHK flat/villa where EVERY room shows practical buying knowledge + light humor:
    - Scene 1 (Viral Hook + Entrance Foyer): Funny/shocking hook about sample house lighting tricks while entering a grand modern 4BHK foyer.
    - Scene 2 (Grand Living & Dining Area): Show spacious living room + tip on minimum width needed so sofa & dining don't feel cramped.
    - Scene 3 (Master Bedroom 1): Show luxury master bedroom + tip on East/North sunlight & cross-ventilation direction.
    - Scene 4 (Parents Bedroom 2): Show comfortable parents bedroom + tip on washroom anti-skid safety & elderly accessibility.
    - Scene 5 (Kids Bedroom 3): Show modern 3rd bedroom + tip on wardrobe depth & study space layout.
    - Scene 6 (Guest / WFH Bedroom 4): Show stylish 4th bedroom + tip on acoustic privacy & higher resale value of a true 4BHK.
    - Scene 7 (Modular Kitchen & Utility Balcony): Show Italian kitchen + tip on wet-dry utility separation & chimney ducting check.
    - Scene 8 (Wide Balcony View + Viral CTA): Show luxury balcony view + ask viewers "3BHK ke 4BHK? Comment karo!" & share with family.
    """

prompt = f"""
You are Gujarat's #1 viral real estate creator & advisor (known for witty, relatable, entertaining yet deeply informative Gujarati edutainment reels in Ahmedabad & Gandhinagar).
Today's Theme: {category}
{news_context}

Strict Script Rules:
- Language: Natural, energetic, spoken Ahmedabad/Gujarati style with light humor (mix everyday English words like 4BHK, Sample House, Carpet Area, Loading, EMI, ROI, RERA, Budget naturally).
- CRITICAL LENGTH RULE: Total video MUST be 40 to 45 seconds. Write STRICTLY 10 to 13 spoken words per scene so each scene takes ~5 seconds in Gujarati voiceover.
- {scene_instruction}

For each scene, provide:
1. "gujarati_text": Spoken Gujarati voiceover (10 to 13 words max).
2. "image_prompt": Ultra-photorealistic architectural interior/exterior photography prompt in English (9:16 vertical, modern luxury Indian 4BHK home, natural daylight, cinematic wide-angle shot, 8k resolution, sharp focus, zero text).

Also provide an engaging Instagram "caption" in Gujarati + English with a comment-trigger question and hashtags (#AhmedabadRealEstate #Gandhinagar #4BHK #GujaratProperty #HomeBuyingTips #RealShree).

Return ONLY valid JSON:
{{
  "scenes": [
    {{"gujarati_text": "...", "image_prompt": "..."}}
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
            print(f"Model {m} busy (attempt {attempt+1}), retrying in 10s...", e)
            time.sleep(10)
    if response:
        break

if not response or not response.text:
    raise RuntimeError("All Gemini models failed after retries.")

data = json.loads(response.text.strip())


async def generate_voice(text, filename):
    communicate = edge_tts.Communicate(text, "gu-IN-NiranjanNeural", rate="+8%", pitch="+2Hz")
    await communicate.save(filename)

def generate_image(img_prompt, filename):
    cf_host = "api." + "cloudflare.com"
    headers = {"Authorization": f"Bearer {CF_API_TOKEN}"}
    clean_prompt = img_prompt[:450]

    # Try Flux-1-Schnell (8 steps for sharper, ultra-realistic architectural details)
    url1 = f"https://{cf_host}/client/v4/accounts/{CF_ACCOUNT_ID}/ai/run/@cf/black-forest-labs/flux-1-schnell"
    res = requests.post(url1, headers=headers, json={"prompt": clean_prompt, "steps": 8}, timeout=60)
    if res.status_code == 200:
        img_b64 = res.json()["result"]["image"]
        with open(filename, "wb") as f:
            f.write(base64.b64decode(img_b64))
        return

    print("Flux error:", res.status_code, res.text)
    url2 = f"https://{cf_host}/client/v4/accounts/{CF_ACCOUNT_ID}/ai/run/@cf/stabilityai/stable-diffusion-xl-base-1.0"
    res2 = requests.post(url2, headers=headers, json={"prompt": clean_prompt, "width": 576, "height": 1024}, timeout=60)
    res2.raise_for_status()
    with open(filename, "wb") as f:
        f.write(res2.content)

def get_audio_duration(filename):
    cmd = ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "default=noprint_wrappers=1:nokey=1", filename]
    return float(subprocess.check_output(cmd).decode().strip())

clip_files = []
for i, scene in enumerate(data["scenes"]):
    audio_file = f"audio_{i}.mp3"
    img_file = f"img_{i}.jpg"
    clip_file = f"clip_{i}.mp4"

    asyncio.run(generate_voice(scene["gujarati_text"], audio_file))
    generate_image(scene["image_prompt"], img_file)
    duration = get_audio_duration(audio_file)
    frames = int(duration * 30)

    zoom_expr = "min(zoom+0.0015,1.25)" if i % 2 == 0 else "if(lte(zoom,1.0),1.25,max(1.001,zoom-0.0015))"

    # High-Quality 1080x1920 encoding (CRF 18, yuv420p limited/tv range, bt709, 192k AAC)
    ffmpeg_cmd = [
        "ffmpeg", "-y", "-loop", "1", "-i", img_file, "-i", audio_file,
        "-vf", f"scale=1080:1920:force_original_aspect_ratio=increase:flags=lanczos,crop=1080:1920,zoompan=z='{zoom_expr}':d={frames}:x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':s=1080x1920:fps=30,format=yuv420p",
        "-c:v", "libx264", "-preset", "slow", "-crf", "18",
        "-pix_fmt", "yuv420p", "-color_range", "tv", "-colorspace", "bt709",
        "-t", str(duration),
        "-c:a", "aac", "-b:a", "192k", "-ar", "44100", "-shortest", clip_file
    ]
    subprocess.run(ffmpeg_cmd, check=True)
    clip_files.append(clip_file)

with open("concat.txt", "w") as f:
    for cf in clip_files:
        f.write(f"file '{cf}'\n")

subprocess.run(["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", "concat.txt", "-c", "copy", "-movflags", "+faststart", "final_reel.mp4"], check=True)

def upload_video(filepath):
    gh_token = os.environ.get("GITHUB_TOKEN", "").strip()
    gh_repo = os.environ.get("GITHUB_REPOSITORY", "").strip()
    if gh_token and gh_repo:
        try:
            tag_name = f"reel-{int(time.time())}"
            headers = {
                "Authorization": f"Bearer {gh_token}",
                "Accept": "application/vnd.github+json"
            }
            gh_host = "api." + "github.com"
            gh_api = f"https://{gh_host}/repos/{gh_repo}/releases"
            rel_res = requests.post(
                gh_api,
                headers=headers,
                json={"tag_name": tag_name, "name": tag_name, "prerelease": True},
                timeout=30
            ).json()
            print("Release response:", rel_res)
            upload_url = rel_res["upload_url"].split("{")[0]
            with open(filepath, "rb") as f:
                asset_res = requests.post(
                    f"{upload_url}?name=final_reel.mp4",
                    headers={**headers, "Content-Type": "video/mp4"},
                    data=f,
                    timeout=120
                ).json()
            dl_url = asset_res.get("browser_download_url", "")
            if dl_url.startswith("https://"):
                return dl_url
        except Exception as e:
            print("GitHub Release upload error:", e)
    return ""

    
video_url = upload_video("final_reel.mp4")
print("Public Video URL:", video_url)
if not video_url.startswith("https://"):
    raise RuntimeError("Video upload failed; did not receive a valid https URL.")

# Graph API v25.0
ig_host = "graph." + ("instagram.com" if IG_ACCESS_TOKEN.startswith("IG") else "facebook.com")
ig_base = f"https://{ig_host}/v25.0/"

r1 = requests.post(
    f"{ig_base}{IG_USER_ID}/media",
    data={"media_type": "REELS", "video_url": video_url, "caption": data["caption"], "access_token": IG_ACCESS_TOKEN},
    timeout=60
).json()
print("Container Response:", r1)

if "id" not in r1:
    raise RuntimeError(f"Failed to create Instagram media container: {r1}")

creation_id = r1["id"]

# Poll up to 10 minutes (60 attempts x 10s) until status_code is FINISHED
is_finished = False
for attempt in range(60):
    time.sleep(10)
    status_res = requests.get(
        f"{ig_base}{creation_id}",
        params={"fields": "status_code,status", "access_token": IG_ACCESS_TOKEN},
        timeout=30
    ).json()
    print(f"Processing check {attempt + 1}/60:", status_res)
    code = status_res.get("status_code")
    if code == "FINISHED":
        is_finished = True
        break
    if code in ("ERROR", "EXPIRED"):
        raise RuntimeError(f"Instagram video processing failed: {status_res}")

if not is_finished:
    raise RuntimeError("Timed out after 10 minutes waiting for Instagram container to finish processing.")

r2 = requests.post(
    f"{ig_base}{IG_USER_ID}/media_publish",
    data={"creation_id": creation_id, "access_token": IG_ACCESS_TOKEN},
    timeout=60
).json()
print("Published Reel Response:", r2)

if "id" not in r2:
    raise RuntimeError(f"Failed to publish Reel: {r2}")
print("SUCCESS! High-Quality Reel is live on Instagram!")


