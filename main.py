import os
import json
import time
import wave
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

# 1. Exact IST Timezone
ist_now = datetime.datetime.now(ZoneInfo("Asia/Kolkata"))
day_idx = ist_now.weekday()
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
        news_context = "Real Verified Headlines (Do NOT invent fake news):\n" + "\n".join(headlines)
    else:
        category = "Evergreen Gujarat Real Estate Growth Trends (SG Highway, GIFT City, Bopal, Gota)"
        news_context = "Focus on verified infrastructure growth corridors in Ahmedabad & Gandhinagar."
    scene_instruction = """
    Create 7 high-energy scenes (40-45 seconds total):
    - Scene 1 (Breaking Trend Hook): Curiosity-driven hook about Gujarat/Ahmedabad/Gandhinagar real estate.
    - Scene 2 (What Is Happening): Explain the update in super simple, witty Gujarati.
    - Scene 3 (Area Boom #1): How SG Highway / Shilaj / Bopal / Gota is impacted.
    - Scene 4 (Area Boom #2): GIFT City / Gandhinagar / Ring Road infrastructure impact.
    - Scene 5 (Price Reality Check): Practical reality check for buyers.
    - Scene 6 (Smart Action Plan): Actionable advice for middle-class buyers & investors.
    - Scene 7 (Viral CTA): Ask viewers their opinion in comments ("તમારું શું માનવું છે? કોમેન્ટ કરો!") & follow.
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
    - Scene 8 (Wide Balcony View + Viral CTA): Show luxury balcony view + ask viewers "3BHK કે 4BHK? કોમેન્ટ કરો!" & share with family.
    """

prompt = f"""
You are Gujarat's #1 viral real estate creator in Ahmedabad & Gandhinagar.
Today's Theme: {category}
{news_context}

CRITICAL LANGUAGE & STYLE RULES:
- Write in 100% natural, casual, spoken Amdavadi/Gujarati (તળપદી અને બોલચાલની ભાષા — જેમ કે "ભાઈ, છાપામાં જાહેરાત આવે ત્યારે તો ગાડી નીકળી ગઈ હોય!", "બિલ્ડરની આ ચાલાકી સમજી લેજો").
- NEVER use awkward transliterated words like "અમડાબાડ" — write proper phonetic Gujarati like "અમદાવાદ", "ગાંધીનગર", "ફ્લેટ", "બજેટ", "કાર્પેટ એરિયા", "લોન".
- Write STRICTLY 10 to 13 spoken words per scene so total video is 40 to 45 seconds.
- {scene_instruction}

For each scene, provide:
1. "gujarati_text": Spoken Gujarati voiceover (10 to 13 words max, natural human flow).
2. "screen_headline": Short 3 to 5 word punchy English/Gujarati headline for the center banner (e.g., "CHECK CARPET AREA FIRST", "HIGHWAY LAND SECRET").
3. "visual_query": 2-3 word English search query for real property/highway/home video on Pixabay (e.g., "luxury modern living room", "highway construction aerial", "modern villa exterior").
4. "image_prompt": Ultra-photorealistic architectural photo prompt in English (fallback if video not found, 8k, no text).

Also provide an engaging Instagram "caption" in Gujarati + English with hashtags (#AhmedabadRealEstate #Gandhinagar #4BHK #GujaratProperty #RealShree).

Return ONLY valid JSON:
{{
  "scenes": [
    {{"gujarati_text": "...", "screen_headline": "...", "visual_query": "...", "image_prompt": "..."}}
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
            print(f"Model {m} busy (attempt {attempt+1}), retrying...", e)
            time.sleep(10)
    if response:
        break

if not response or not response.text:
    raise RuntimeError("All Gemini models failed.")

data = json.loads(response.text.strip())
# 2. Download Real Office Presenter Video (Bottom Half of Split-Screen) from Pixabay
def fetch_presenter_video(filename="presenter.mp4"):
    pb_host = "pixabay." + "com"
    url = f"https://{pb_host}/api/videos/"
    queries = ["man talking office microphone", "businessman speaking podcast", "indian man talking office", "man speaking camera office"]
    for q in queries:
        res = requests.get(url, params={"key": PIXABAY_API_KEY, "q": q, "per_page": 10}, timeout=30).json()
        hits = res.get("hits", [])
        if hits:
            vid = random.choice(hits)
            vid_url = vid["videos"]["medium"]["url"]
            with requests.get(vid_url, stream=True, timeout=60) as r:
                r.raise_for_status()
                with open(filename, "wb") as f:
                    for chunk in r.iter_content(chunk_size=8192):
                        f.write(chunk)
            return True
    return False

has_presenter = fetch_presenter_video("presenter.mp4")

# 3. Generate Natural Human-Like Gujarati Voice (Gemini Native Audio with Edge-TTS fallback)
def generate_realistic_voice(text, out_wav):
    try:
        audio_prompt = f"Speak this Gujarati line naturally like a friendly, energetic Gujarati real estate advisor talking to a friend in Ahmedabad (no robotic tone, natural pauses): {text}"
        res = client.models.generate_content(
            model="gemini-2.5-flash",
            contents=audio_prompt,
            config=types.GenerateContentConfig(
                response_modalities=["AUDIO"],
                speech_config=types.SpeechConfig(
                    voice_config=types.VoiceConfig(
                        prebuilt_voice_config=types.PrebuiltVoiceConfig(voice_name="Puck")
                    )
                )
            )
        )
        for part in res.candidates[0].content.parts:
            if part.inline_data and part.inline_data.data:
                pcm_bytes = part.inline_data.data
                with wave.open(out_wav, "wb") as wf:
                    wf.setnchannels(1)
                    wf.setsampwidth(2)
                    wf.setframerate(24000)
                    wf.writeframes(pcm_bytes)
                return
    except Exception as e:
        print("Gemini Native Audio fallback to Edge-TTS:", e)

    async def _edge():
        comm = edge_tts.Communicate(text, "gu-IN-NiranjanNeural", rate="+6%", pitch="+1Hz")
        await comm.save(out_wav + ".mp3")
    asyncio.run(_edge())
    subprocess.run(["ffmpeg", "-y", "-i", out_wav + ".mp3", out_wav], check=True)

# 4. Fetch Real Property B-Roll Video (Top Half) from Pixabay or AI Fallback
def fetch_top_broll(query, img_prompt, idx):
    pb_host = "pixabay." + "com"
    url = f"https://{pb_host}/api/videos/"
    res = requests.get(url, params={"key": PIXABAY_API_KEY, "q": query, "per_page": 8}, timeout=30).json()
    hits = res.get("hits", [])
    if hits:
        vid = random.choice(hits)
        vid_url = vid["videos"]["medium"]["url"]
        vfile = f"top_vid_{idx}.mp4"
        with requests.get(vid_url, stream=True, timeout=60) as r:
            r.raise_for_status()
            with open(vfile, "wb") as f:
                for chunk in r.iter_content(chunk_size=8192):
                    f.write(chunk)
        return vfile, True

    # Fallback to Cloudflare Realistic Image
    cf_host = "api." + "cloudflare.com"
    headers = {"Authorization": f"Bearer {CF_API_TOKEN}"}
    url1 = f"https://{cf_host}/client/v4/accounts/{CF_ACCOUNT_ID}/ai/run/@cf/black-forest-labs/flux-1-schnell"
    r_img = requests.post(url1, headers=headers, json={"prompt": img_prompt[:450], "steps": 8}, timeout=60)
    ifile = f"top_img_{idx}.jpg"
    if r_img.status_code == 200:
        with open(ifile, "wb") as f:
            f.write(base64.b64decode(r_img.json()["result"]["image"]))
        return ifile, False
    raise RuntimeError("Failed to fetch top visual.")

def get_audio_duration(filename):
    cmd = ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "default=noprint_wrappers=1:nokey=1", filename]
    return float(subprocess.check_output(cmd).decode().strip())

clip_files = []
for i, scene in enumerate(data["scenes"]):
    audio_file = f"audio_{i}.wav"
    clip_file = f"clip_{i}.mp4"

    generate_realistic_voice(scene["gujarati_text"], audio_file)
    duration = get_audio_duration(audio_file)
    frames = int(duration * 30)

    top_path, is_video = fetch_top_broll(scene["visual_query"], scene["image_prompt"], i)

    # Clean text for FFmpeg drawtext banner
    banner_text = scene["screen_headline"].upper().replace(":", "").replace("'", "").replace('"', "")[:36]

    if is_video and has_presenter:
        # Split-Screen: Top 960px Real B-Roll + Bottom 960px Office Presenter + Center Bold Yellow/White Banner
        filter_complex = (
            f"[0:v]scale=1080:960:force_original_aspect_ratio=increase,crop=1080:960,setsar=1[top];"
            f"[1:v]scale=1080:960:force_original_aspect_ratio=increase,crop=1080:960,setsar=1[bot];"
            f"[top][bot]vstack=inputs=2,"
            f"drawbox=x=40:y=890:w=1000:h=140:color=black@0.82:t=fill,"
            f"drawtext=fontfile=/usr/share/fonts/truetype/noto/NotoSans-Bold.ttf:text='{banner_text}':fontcolor=yellow:fontsize=46:x=(w-text_w)/2:y=935,"
            f"format=yuv420p[v]"
        )
        ffmpeg_cmd = [
            "ffmpeg", "-y", "-stream_loop", "-1", "-i", top_path,
            "-stream_loop", "-1", "-i", "presenter.mp4",
            "-i", audio_file,
            "-filter_complex", filter_complex,
            "-map", "[v]", "-map", "2:a",
            "-c:v", "libx264", "-preset", "medium", "-crf", "19",
            "-pix_fmt", "yuv420p", "-color_range", "tv", "-colorspace", "bt709",
            "-t", str(duration), "-c:a", "aac", "-b:a", "192k", "-ar", "44100", "-shortest", clip_file
        ]
    else:
        # Image fallback with zoom + bold center banner
        ffmpeg_cmd = [
            "ffmpeg", "-y", "-loop", "1", "-i", top_path, "-i", audio_file,
            "-vf", f"scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,zoompan=z='min(zoom+0.0015,1.22)':d={frames}:x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':s=1080x1920:fps=30,drawbox=x=40:y=1350:w=1000:h=140:color=black@0.82:t=fill,drawtext=fontfile=/usr/share/fonts/truetype/noto/NotoSans-Bold.ttf:text='{banner_text}':fontcolor=yellow:fontsize=46:x=(w-text_w)/2:y=1395,format=yuv420p",
            "-c:v", "libx264", "-preset", "medium", "-crf", "19",
            "-pix_fmt", "yuv420p", "-color_range", "tv", "-colorspace", "bt709",
            "-t", str(duration), "-c:a", "aac", "-b:a", "192k", "-ar", "44100", "-shortest", clip_file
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
            headers = {"Authorization": f"Bearer {gh_token}", "Accept": "application/vnd.github+json"}
            gh_host = "api." + "github.com"
            rel_res = requests.post(
                f"https://{gh_host}/repos/{gh_repo}/releases",
                headers=headers,
                json={"tag_name": tag_name, "name": tag_name, "prerelease": True},
                timeout=30
            ).json()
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
    raise RuntimeError("Video upload failed.")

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
print("SUCCESS! High-Quality Split-Screen Reel is live on Instagram!")
