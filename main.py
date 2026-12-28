import os
import json
import time
import wave
import shutil
import base64
import random
import asyncio
import datetime
import urllib.parse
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
PIXABAY_API_KEY = os.environ.get("PIXABAY_API_KEY", "").strip()
IG_USER_ID = os.environ["IG_USER_ID"].strip()
IG_ACCESS_TOKEN = os.environ["IG_ACCESS_TOKEN"].strip()

client = genai.Client(api_key=GEMINI_API_KEY)

ist_now = datetime.datetime.now(ZoneInfo("Asia/Kolkata"))
day_idx = ist_now.weekday()
news_context = ""

if day_idx in (0, 3):  # Mon, Thu
    category = "Ahmedabad Real Estate Buyer Knowledge (RERA check, Carpet Area vs Super Built-up, Home Loan EMI tips in SG Highway, Bopal, Shilaj, Shela)"
elif day_idx in (2, 5):  # Wed, Sat
    rss_host = "news." + "google.com"
    rss_url = f"https://{rss_host}/rss/search?q=Ahmedabad+Real+Estate+Property+SG+Highway+Bopal+GIFT+City&hl=en-IN&gl=IN&ceid=IN:en"
    feed = feedparser.parse(rss_url)
    headlines = [entry.title for entry in feed.entries[:5]]
    category = "Ahmedabad Real Estate Market Trends & Infrastructure Growth (SG Highway, Ring Road, Metro, GIFT City)"
    news_context = "Verified Headlines:\n" + "\n".join(headlines) if headlines else "Focus heavily on Ahmedabad growth areas: SG Highway, Shilaj, Shela, Vaishnodevi, Gota."
else:  # Tue, Fri, Sun
    category = "Luxury 4BHK Home Walk-in Tour in Ahmedabad with Smart Buyer Knowledge"

prompt = f"""
You are a trustworthy, warm, 28-year-old Gujarati female real estate advisor in Ahmedabad (brand: RealShree).
Today's Theme: {category}
{news_context}

Create a 7-scene original Instagram Reel (40-45 seconds total) focused 100% on AHMEDABAD real estate.
STRICT ORIGINALITY & LANGUAGE RULES:
- Write 100% original, fresh content (never copy any existing video).
- Language: Sweet, warm, natural, spoken Amdavadi/Gujarati (તળપદી અને મીઠી બોલચાલની ભાષા — e.g., "નમસ્કાર અમદાવાદ, ઘર લેતા પહેલા આ ખાસ જાણી લેજો..."). Spell Ahmedabad areas properly: "અમદાવાદ", "બોપલ", "શિલજ", "શેલા", "ગોતા".
- Length: STRICTLY 10 to 13 spoken words per scene so total video is 40-45 seconds.
- Mix "layout_type" across the 7 scenes:
  - Scene 1 (Hook): "split_advisor"
  - Scenes 2, 3, 4: "full_property"
  - Scene 5 (Main Tip): "split_advisor"
  - Scene 6: "full_property"
  - Scene 7 (CTA): "split_advisor"

For each scene provide:
1. "gujarati_text": Sweet spoken Gujarati (10-13 words, use commas and '...' for natural pauses).
2. "screen_headline": 3-4 word bold English banner text (e.g., "AHMEDABAD BUYER RULE", "BOPAL & SHELA UPDATE").
3. "layout_type": Either "full_property" or "split_advisor".
4. "property_prompt": Ultra-photorealistic DSLR architectural photo prompt in English of modern luxury Indian apartments, wide urban road, or 4BHK interior in Ahmedabad, Gujarat in daylight, authentic Indian architecture, 8k, no text.

Also provide a viral Instagram "caption" in Gujarati + English with a comment question and trending Ahmedabad hashtags (#AhmedabadRealEstate #Amdavad #AhmedabadProperty #SGHighway #Bopal #Shilaj #4BHKAhmedabad #GujaratRealEstate #HomeBuyingTips #RealShree).

Return ONLY valid JSON:
{{
  "scenes": [
    {{"gujarati_text": "...", "screen_headline": "...", "layout_type": "split_advisor", "property_prompt": "..."}}
  ],
  "caption": "..."
}}
"""

models_to_try = ["gemini-3.5-flash-lite", "gemini-3.5-flash", "gemini-2.5-flash"]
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

parsed = json.loads(response.text.strip())
raw_scenes = parsed if isinstance(parsed, list) else parsed.get("scenes", [])
clean_scenes = []
for s in raw_scenes:
    if isinstance(s, dict):
        g_text = s.get("gujarati_text") or s.get("voiceover") or s.get("text") or "અમદાવાદ રિયલ એસ્ટેટમાં રોકાણ કરતા પહેલા આ ખાસ જાણી લેજો."
        clean_scenes.append({
            "gujarati_text": g_text,
            "screen_headline": s.get("screen_headline") or "AHMEDABAD REALTY",
            "layout_type": s.get("layout_type", "full_property"),
            "property_prompt": s.get("property_prompt") or "Ultra-photorealistic modern luxury Indian apartment building in Ahmedabad Gujarat, daylight, Indian architecture, 8k, no text"
        })

data = {
    "scenes": clean_scenes,
    "caption": parsed.get("caption") if isinstance(parsed, dict) and parsed.get("caption") else "અમદાવાદ રિયલ એસ્ટેટની ખાસ માહિતી! તમારા મિત્રો સાથે શેર કરો. #AhmedabadRealEstate #Amdavad #AhmedabadProperty #SGHighway #Bopal #Shilaj #GujaratRealEstate #RealShree"
}
def generate_realistic_voice(text, out_wav):
    tts_models = ["gemini-2.5-pro-preview-tts", "gemini-2.5-flash-preview-tts"]
    styled_prompt = (
        "Audio Profile: Warm, sweet, trustworthy 28-year-old Gujarati female real estate advisor from Ahmedabad.\n"
        "Director's Note: Style: Promo / Hype (Warm, energetic, natural conversational flow). "
        "Pace: Natural human pace with realistic breathing pauses. Accent: Neutral Indian Gujarati.\n\n"
        f"Speak ONLY this exact Gujarati text:\n{text}"
    )
    for model_name in tts_models:
        for attempt in range(2):
            try:
                res = client.models.generate_content(
                    model=model_name,
                    contents=styled_prompt,
                    config=types.GenerateContentConfig(
                        response_modalities=["AUDIO"],
                        speech_config=types.SpeechConfig(
                            voice_config=types.VoiceConfig(
                                prebuilt_voice_config=types.PrebuiltVoiceConfig(voice_name="Zephyr")
                            )
                        )
                    )
                )
                for part in res.candidates[0].content.parts:
                    if part.inline_data and part.inline_data.data:
                        with wave.open(out_wav, "wb") as wf:
                            wf.setnchannels(1)
                            wf.setsampwidth(2)
                            wf.setframerate(24000)
                            wf.writeframes(part.inline_data.data)
                        if os.path.exists(out_wav) and os.path.getsize(out_wav) > 1000:
                            print(f"SUCCESS: Studio Gujarati Voice via {model_name}!")
                            return
            except Exception as e:
                print(f"TTS {model_name} attempt {attempt+1} info:", e)
                time.sleep(3)

    async def _edge():
        comm = edge_tts.Communicate(text, "gu-IN-DhwaniNeural", rate="-3%", pitch="+2Hz")
        await comm.save(out_wav + ".mp3")
    asyncio.run(_edge())
    subprocess.run(["ffmpeg", "-y", "-i", out_wav + ".mp3", out_wav], check=True)

def generate_cf_image(img_prompt, filename):
    cf_host = "api." + "cloudflare.com"
    headers = {"Authorization": f"Bearer {CF_API_TOKEN}"}
    clean_p = (img_prompt + ", Indian city Ahmedabad architecture, authentic Indian style")[:450]

    try:
        url1 = f"https://{cf_host}/client/v4/accounts/{CF_ACCOUNT_ID}/ai/run/@cf/black-forest-labs/flux-1-schnell"
        res = requests.post(url1, headers=headers, json={"prompt": clean_p, "steps": 6}, timeout=45)
        if res.status_code == 200 and "result" in res.json():
            with open(filename, "wb") as f:
                f.write(base64.b64decode(res.json()["result"]["image"]))
            return True
    except Exception:
        pass

    encoded_p = urllib.parse.quote(clean_p)
    poll_host = "image.pollinations." + "ai"
    for attempt in range(3):
        try:
            time.sleep(5)
            poll_url = f"https://{poll_host}/prompt/{encoded_p}?width=768&height=1024&nologo=true&seed={int(time.time()) + attempt}"
            r_poll = requests.get(poll_url, timeout=60)
            if r_poll.status_code == 200 and len(r_poll.content) > 5000:
                with open(filename, "wb") as f:
                    f.write(r_poll.content)
                return True
        except Exception:
            pass

    if PIXABAY_API_KEY:
        try:
            pb_host = "pixabay." + "com"
            r_pb = requests.get(f"https://{pb_host}/api/", params={"key": PIXABAY_API_KEY, "q": "modern luxury apartment interior", "image_type": "photo", "per_page": 10}, timeout=30).json()
            hits = r_pb.get("hits", [])
            if hits:
                img_u = random.choice(hits)["largeImageURL"]
                with open(filename, "wb") as f:
                    f.write(requests.get(img_u, timeout=30).content)
                return True
        except Exception:
            pass
    return False
def get_audio_duration(filename):
    cmd = ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "default=noprint_wrappers=1:nokey=1", filename]
    return float(subprocess.check_output(cmd).decode().strip())

def generate_lipsync_video(face_img, audio_wav, out_mp4):
    try:
        from gradio_client import Client, handle_file
        hf_spaces = ["fffiloni/SadTalker", "vinthony/SadTalker", "camenduru/SadTalker"]
        for space in hf_spaces:
            try:
                hf_client = Client(space, verbose=False)
                result = hf_client.predict(
                    source_image=handle_file(face_img),
                    driven_audio=handle_file(audio_wav),
                    preprocess="crop",
                    still_mode=True,
                    use_enhancer=False,
                    batch_size=1,
                    size_of_image=256,
                    pose_style=0,
                    api_name="/test"
                )
                vid_path = result if isinstance(result, str) else result[0]
                if vid_path and os.path.exists(vid_path):
                    shutil.copy(vid_path, out_mp4)
                    print(f"SUCCESS: Lip-Sync generated via {space}!")
                    return True
            except Exception as e:
                print(f"HF Space {space} busy:", e)
    except Exception as e:
        print("Gradio client skip:", e)
    return False

if not os.path.exists("advisor.jpg"):
    generate_cf_image(
        "Photorealistic DSLR portrait of a charming 28-year-old Gujarati Indian female real estate advisor in formal corporate blazer, warm confident smile, modern Ahmedabad office background, natural Indian skin tone, 8k",
        "advisor.jpg"
    )

clip_files = []
for i, scene in enumerate(data["scenes"]):
    audio_file = f"audio_{i}.wav"
    clip_file = f"clip_{i}.mp4"

    generate_realistic_voice(scene["gujarati_text"], audio_file)
    duration = get_audio_duration(audio_file)
    frames = int(duration * 30)

    prop_img = f"prop_{i}.jpg"
    if not generate_cf_image(scene["property_prompt"], prop_img):
        raise RuntimeError(f"Failed property image {i}")

    banner_text = scene["screen_headline"].upper().replace(":", "").replace("'", "").replace('"', "")[:34]

    if scene.get("layout_type") == "split_advisor" and os.path.exists("advisor.jpg"):
        lipsync_vid = f"lipsync_{i}.mp4"
        has_lipsync = generate_lipsync_video("advisor.jpg", audio_file, lipsync_vid)

        if has_lipsync and os.path.exists(lipsync_vid):
            filter_complex = (
                f"[0:v]scale=1080:960:force_original_aspect_ratio=increase,crop=1080:960,zoompan=z='min(zoom+0.0015,1.2)':d={frames}:x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':s=1080x960:fps=30,setsar=1[top];"
                f"[1:v]fps=30,scale=1080:960:force_original_aspect_ratio=increase,crop=1080:960,setsar=1[bot];"
                f"[top][bot]vstack=inputs=2,"
                f"drawbox=x=40:y=895:w=1000:h=130:color=black@0.85:t=fill,"
                f"drawtext=fontfile=/usr/share/fonts/truetype/noto/NotoSans-Bold.ttf:text='{banner_text}':fontcolor=yellow:fontsize=44:x=(w-text_w)/2:y=938,"
                f"fps=30,setsar=1,format=yuv420p[v]"
            )
            ffmpeg_cmd = [
                "ffmpeg", "-y", "-loop", "1", "-i", prop_img, "-stream_loop", "-1", "-i", lipsync_vid, "-i", audio_file,
                "-filter_complex", filter_complex, "-map", "[v]", "-map", "2:a:0",
                "-c:v", "libx264", "-preset", "medium", "-crf", "19", "-r", "30",
                "-pix_fmt", "yuv420p", "-color_range", "tv", "-colorspace", "bt709",
                "-t", str(duration), "-c:a", "aac", "-b:a", "192k", "-ar", "44100", "-ac", "2", "-shortest", clip_file
            ]
        else:
            filter_complex = (
                f"[0:v]scale=1080:960:force_original_aspect_ratio=increase,crop=1080:960,zoompan=z='min(zoom+0.0015,1.2)':d={frames}:x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':s=1080x960:fps=30,setsar=1[top];"
                f"[1:v]scale=1080:960:force_original_aspect_ratio=increase,crop=1080:960,zoompan=z='1.03+0.015*sin(on/3)':d={frames}:x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':s=1080x960:fps=30,setsar=1[bot];"
                f"[top][bot]vstack=inputs=2,"
                f"drawbox=x=40:y=895:w=1000:h=130:color=black@0.85:t=fill,"
                f"drawtext=fontfile=/usr/share/fonts/truetype/noto/NotoSans-Bold.ttf:text='{banner_text}':fontcolor=yellow:fontsize=44:x=(w-text_w)/2:y=938,"
                f"fps=30,setsar=1,format=yuv420p[v]"
            )
            ffmpeg_cmd = [
                "ffmpeg", "-y", "-loop", "1", "-i", prop_img, "-loop", "1", "-i", "advisor.jpg", "-i", audio_file,
                "-filter_complex", filter_complex, "-map", "[v]", "-map", "2:a:0",
                "-c:v", "libx264", "-preset", "medium", "-crf", "19", "-r", "30",
                "-pix_fmt", "yuv420p", "-color_range", "tv", "-colorspace", "bt709",
                "-t", str(duration), "-c:a", "aac", "-b:a", "192k", "-ar", "44100", "-ac", "2", "-shortest", clip_file
            ]
    else:
        vf_str = (
            f"scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,"
            f"zoompan=z='min(zoom+0.0015,1.22)':d={frames}:x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':s=1080x1920:fps=30,setsar=1,"
            f"drawbox=x=40:y=1420:w=1000:h=130:color=black@0.85:t=fill,"
            f"drawtext=fontfile=/usr/share/fonts/truetype/noto/NotoSans-Bold.ttf:text='{banner_text}':fontcolor=yellow:fontsize=44:x=(w-text_w)/2:y=1463,format=yuv420p"
        )
        ffmpeg_cmd = [
            "ffmpeg", "-y", "-loop", "1", "-i", prop_img, "-i", audio_file,
            "-map", "0:v:0", "-map", "1:a:0",
            "-vf", vf_str, "-c:v", "libx264", "-preset", "medium", "-crf", "19", "-r", "30",
            "-pix_fmt", "yuv420p", "-color_range", "tv", "-colorspace", "bt709",
            "-t", str(duration), "-c:a", "aac", "-b:a", "192k", "-ar", "44100", "-ac", "2", "-shortest", clip_file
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
    return asset_res.get("browser_download_url", "")

video_url = upload_video("final_reel.mp4")
if not video_url.startswith("https://"):
    raise RuntimeError("Video upload failed.")

ig_host = "graph." + ("instagram.com" if IG_ACCESS_TOKEN.startswith("IG") else "facebook.com")
ig_base = f"https://{ig_host}/v25.0/"

r1 = requests.post(
    f"{ig_base}{IG_USER_ID}/media",
    data={"media_type": "REELS", "video_url": video_url, "caption": data["caption"], "access_token": IG_ACCESS_TOKEN},
    timeout=60
).json()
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
if "id" not in r2:
    raise RuntimeError(f"Publish failed: {r2}")
print("SUCCESS! Original Ahmedabad Reel with Lip-Sync Advisor is live!")
