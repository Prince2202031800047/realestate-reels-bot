import os
import json
import time
import base64
import asyncio
import datetime
import subprocess
import requests
import feedparser
import edge_tts
from google import genai

GEMINI_API_KEY = os.environ["GEMINI_API_KEY"].strip()
CF_ACCOUNT_ID = os.environ["CF_ACCOUNT_ID"].strip()
CF_API_TOKEN = os.environ["CF_API_TOKEN"].strip()
IG_USER_ID = os.environ["IG_USER_ID"].strip()
IG_ACCESS_TOKEN = os.environ["IG_ACCESS_TOKEN"].strip()

client = genai.Client(api_key=GEMINI_API_KEY)

day_idx = datetime.datetime.now().weekday()
if day_idx == 0 or day_idx == 3:
    category = "Property Knowledge & Hidden Builder Traps (RERA, 7/12 Utara, Carpet Area vs Super Built-up, Home Loan EMI hacks in Ahmedabad/Gandhinagar)"
    scene_instruction = """
    Create 7 high-energy, entertaining scenes (40-45 seconds total):
    - Scene 1 (Scroll-Stopping Hook - 5s): Funny yet shocking reality check for home buyers in Ahmedabad/Gandhinagar so they never scroll away.
    - Scene 2 (The Common Mistake - 6s): Relatable humorous example of how buyers get fooled by fancy brochures.
    - Scene 3 (Secret #1 - 6s): Practical legal/RERA check buyers always miss.
    - Scene 4 (Secret #2 - 6s): Smart carpet area or loading calculation hack.
    - Scene 5 (Secret #3 - 6s): Home loan / hidden charges saving trick.
    - Scene 6 (Pro Buyer Rule - 6s): Golden rule before signing the booking form.
    - Scene 7 (Viral CTA - 5s): Ask a fun, relatable question to spark comments & tell them to share with a friend planning to buy a home.
    """
elif day_idx == 2 or day_idx == 5:
    category = "Trending Real Estate News, Metro, Bullet Train & GIFT City Impact in Gujarat"
    scene_instruction = """
    Create 7 high-energy scenes (40-45 seconds total):
    - Scene 1 (Breaking News Hook - 5s): Urgent, curiosity-driven hook about Gujarat/Ahmedabad/Gandhinagar real estate news.
    - Scene 2 (What Happened - 6s): Explain the news in super simple, witty Gujarati.
    - Scene 3 (Area Boom #1 - 6s): How SG Highway / Shilaj / Bopal / Gota will be affected.
    - Scene 4 (Area Boom #2 - 6s): GIFT City / Gandhinagar / Ring Road infrastructure impact.
    - Scene 5 (Price Reality Check - 6s): Will property rates actually jump or is it just hype?
    - Scene 6 (Smart Action Plan - 6s): Practical advice for middle-class buyers & investors right now.
    - Scene 7 (Viral CTA - 5s): Ask viewers their opinion in comments ("Tamaru su manvu chhe? Comment karo!") & follow for daily updates.
    """
else:
    category = "4BHK Luxury AI Home Walk-in Tour with Smart Buyer Knowledge"
    scene_instruction = """
    Create an 8-scene walkthrough (40-45 seconds total) of a luxury 4BHK flat/villa where EVERY single room is shown with practical buying knowledge and light humor:
    - Scene 1 (Viral Hook + Entrance Foyer - 5s): Funny/shocking hook about sample house lighting tricks while entering a grand modern 4BHK foyer.
    - Scene 2 (Grand Living & Dining Area - 6s): Show spacious living room + knowledge tip on minimum width needed so sofa & dining don't feel cramped.
    - Scene 3 (Master Bedroom 1 - 6s): Show luxury master bedroom + tip on East/North sunlight & cross-ventilation direction.
    - Scene 4 (Parents Bedroom 2 - 5s): Show comfortable parents bedroom + tip on washroom anti-skid safety & wheelchair/elderly accessibility.
    - Scene 5 (Kids Bedroom 3 - 5s): Show modern 3rd bedroom + tip on wardrobe depth & study space layout.
    - Scene 6 (Guest / WFH Bedroom 4 - 5s): Show stylish 4th bedroom + tip on acoustic privacy & higher resale value of a true 4BHK.
    - Scene 7 (Modular Kitchen & Utility Balcony - 6s): Show Italian kitchen + tip on wet-dry utility separation & chimney ducting check.
    - Scene 8 (Wide Balcony View + Viral CTA - 5s): Show luxury balcony view + ask viewers "3BHK ke 4BHK? Comment karo!" & share with family.
    """

news_context = ""
if "News" in category:
    rss_host = "news." + "google.com"
    rss_url = f"https://{rss_host}/rss/search?q=Ahmedabad+Gandhinagar+Real+Estate+Property+Gujarat&hl=en-IN&gl=IN&ceid=IN:en"
    feed = feedparser.parse(rss_url)
    headlines = [entry.title for entry in feed.entries[:5]]
    news_context = "Latest Headlines:\n" + "\n".join(headlines)

prompt = f"""
You are Gujarat's #1 viral real estate creator & advisor (known for witty, relatable, entertaining yet deeply informative Gujarati edutainment reels in Ahmedabad & Gandhinagar).
Today's Theme: {category}
{news_context}

Strict Script Rules:
- Language: Natural, energetic, spoken Ahmedabad/Gujarati style with light, relatable humor (mix everyday English real estate words like 4BHK, Sample House, Carpet Area, Loading, EMI, ROI, RERA, Budget naturally). Never sound like a boring newsreader or robot.
- Total video duration MUST be 40 to 45 seconds. Write 14 to 16 spoken words per scene so each scene naturally takes 5 seconds in Gujarati voiceover.
- Every scene must hook the viewer into the next scene.
- {scene_instruction}

For each scene, provide:
1. "gujarati_text": Spoken Gujarati voiceover (1-2 crisp, lively sentences).
2. "image_prompt": Ultra-photorealistic architectural interior/exterior photography prompt in English (9:16 vertical, luxury modern Indian 4BHK home/building, natural daylight, wide-angle cinematic shot, 8k resolution, zero text or watermarks).

Also provide a high-converting Instagram "caption" in Gujarati + English with a strong comment-trigger question and trending hashtags (#AhmedabadRealEstate #Gandhinagar #4BHK #GujaratProperty #HomeBuyingTips #RealShree).

Return ONLY valid JSON:
{{
  "scenes": [
    {{"gujarati_text": "...", "image_prompt": "..."}}
  ],
  "caption": "..."
}}
"""

models_to_try = ["gemini-3.5-flash-lite", "gemini-2.5-flash-lite", "gemini-2.0-flash"]
response = None
for m in models_to_try:
    for attempt in range(3):
        try:
            response = client.models.generate_content(model=m, contents=prompt)
            break
        except Exception as e:
            print(f"Model {m} busy (attempt {attempt+1}), retrying in 10s...", e)
            time.sleep(10)
    if response:
        break

if not response:
    raise RuntimeError("All Gemini models failed after retries.")

raw_json = response.text.strip().removeprefix("```json").removesuffix("```").strip()
data = json.loads(raw_json)
async def generate_voice(text, filename):
    communicate = edge_tts.Communicate(text, "gu-IN-NiranjanNeural", rate="+6%", pitch="+2Hz")
    await communicate.save(filename)

def generate_image(img_prompt, filename):
    cf_host = "api." + "cloudflare.com"
    headers = {"Authorization": f"Bearer {CF_API_TOKEN}"}
    clean_prompt = img_prompt[:450]

    url1 = f"https://{cf_host}/client/v4/accounts/{CF_ACCOUNT_ID}/ai/run/@cf/black-forest-labs/flux-1-schnell"
    res = requests.post(url1, headers=headers, json={"prompt": clean_prompt, "steps": 4})
    if res.status_code == 200:
        img_b64 = res.json()["result"]["image"]
        with open(filename, "wb") as f:
            f.write(base64.b64decode(img_b64))
        return

    print("Flux error:", res.status_code, res.text)
    url2 = f"https://{cf_host}/client/v4/accounts/{CF_ACCOUNT_ID}/ai/run/@cf/stabilityai/stable-diffusion-xl-base-1.0"
    res2 = requests.post(url2, headers=headers, json={"prompt": clean_prompt, "width": 576, "height": 1024})
    if res2.status_code != 200:
        print("SDXL error:", res2.status_code, res2.text)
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

    if i % 2 == 0:
        zoom_expr = "min(zoom+0.0015,1.25)"
    else:
        zoom_expr = "if(lte(zoom,1.0),1.25,max(1.001,zoom-0.0015))"

    ffmpeg_cmd = [
        "ffmpeg", "-y", "-loop", "1", "-i", img_file, "-i", audio_file,
        "-vf", f"scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,zoompan=z='{zoom_expr}':d={frames}:x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':s=1080x1920:fps=30",
        "-c:v", "libx264", "-t", str(duration), "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-shortest", clip_file
    ]
    subprocess.run(ffmpeg_cmd, check=True)
    clip_files.append(clip_file)

with open("concat.txt", "w") as f:
    for cf in clip_files:
        f.write(f"file '{cf}'\n")

subprocess.run(["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", "concat.txt", "-c", "copy", "final_reel.mp4"], check=True)

def upload_video(filepath):
    lb_url = "https://litterbox." + "catbox.moe/resources/internals/api.php"
    with open(filepath, "rb") as f:
        res = requests.post(
            lb_url,
            data={"reqtype": "fileupload", "time": "24h"},
            files={"fileToUpload": ("final_reel.mp4", f, "video/mp4")},
            timeout=120
        )
    url = res.text.strip()
    if url.startswith("https://") and url.endswith(".mp4"):
        return url

    print("Litterbox upload response:", url)
    tf_url = "https://tmpfiles." + "org/api/v1/upload"
    with open(filepath, "rb") as f:
        res2 = requests.post(tf_url, files={"file": ("final_reel.mp4", f, "video/mp4")}, timeout=120).json()
    raw_url = res2.get("data", {}).get("url", "")
    if raw_url:
        return raw_url.replace("tmpfiles.org/", "tmpfiles.org/dl/")
    return ""

video_url = upload_video("final_reel.mp4")
print("Public Video URL:", video_url)
if not video_url.startswith("https://"):
    raise RuntimeError("Video upload failed; did not receive a valid https URL.")

if IG_ACCESS_TOKEN.startswith("IG"):
    ig_host = "graph." + "instagram.com"
else:
    ig_host = "graph." + "facebook.com"

ig_base = f"https://{ig_host}/v21.0/"

create_url = f"{ig_base}{IG_USER_ID}/media"
create_payload = {
    "media_type": "REELS",
    "video_url": video_url,
    "caption": data["caption"],
    "access_token": IG_ACCESS_TOKEN
}
r1 = requests.post(create_url, data=create_payload).json()
print("Container Response:", r1)

if "id" not in r1:
    raise RuntimeError(f"Failed to create Instagram media container: {r1}")

creation_id = r1["id"]

for attempt in range(20):
    time.sleep(10)
    status_url = f"{ig_base}{creation_id}"
    status_res = requests.get(
        status_url,
        params={"fields": "status_code,status", "access_token": IG_ACCESS_TOKEN}
    ).json()
    print(f"Processing check {attempt + 1}:", status_res)
    code = status_res.get("status_code")
    if code == "FINISHED":
        break
    if code == "ERROR":
        raise RuntimeError(f"Instagram video processing failed: {status_res}")

publish_url = f"{ig_base}{IG_USER_ID}/media_publish"
r2 = requests.post(
    publish_url,
    data={"creation_id": creation_id, "access_token": IG_ACCESS_TOKEN}
).json()
print("Published Reel Response:", r2)

if "id" not in r2:
    raise RuntimeError(f"Failed to publish Reel: {r2}")
print("SUCCESS! Reel is live on Instagram!")
