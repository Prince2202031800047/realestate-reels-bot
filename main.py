import os
import re
import json
import time
import wave
import shutil
import base64
import random
import hashlib
import datetime
import urllib.parse
from zoneinfo import ZoneInfo
import subprocess
import requests
import feedparser
from google import genai
from google.genai import types

GEMINI_API_KEY = os.environ["GEMINI_API_KEY"].strip()
CF_ACCOUNT_ID = os.environ["CF_ACCOUNT_ID"].strip()
CF_API_TOKEN = os.environ["CF_API_TOKEN"].strip()
PIXABAY_API_KEY = os.environ.get("PIXABAY_API_KEY", "").strip()
HF_TOKEN = os.environ.get("HF_TOKEN", "").strip()
IG_USER_ID = os.environ["IG_USER_ID"].strip()
IG_ACCESS_TOKEN = os.environ["IG_ACCESS_TOKEN"].strip()

client = genai.Client(api_key=GEMINI_API_KEY)
os.makedirs("tts_cache", exist_ok=True)

ist_now = datetime.datetime.now(ZoneInfo("Asia/Kolkata"))
day_idx = ist_now.weekday()
news_context = ""

if day_idx in (0, 3):
    category = "Ahmedabad & Gandhinagar Real Estate Buyer Secrets (RERA check, Carpet Area vs Super Built-up, Home Loan EMI tips in SG Highway, Bopal, Shilaj, Shela)"
elif day_idx in (2, 5):
    rss_host = "news." + "google.com"
    rss_url = f"https://{rss_host}/rss/search?q=Ahmedabad+Gandhinagar+Real+Estate+Property+GIFT+City&hl=en-IN&gl=IN&ceid=IN:en"
    feed = feedparser.parse(rss_url)
    headlines = [entry.title for entry in feed.entries[:5]]
    category = "Trending Gujarat Real Estate News & Infrastructure Boom (SG Highway, Ring Road, Metro, GIFT City Gandhinagar)"
    news_context = "Verified Headlines:\n" + "\n".join(headlines) if headlines else "Focus on Ahmedabad & Gandhinagar growth areas: SG Highway, Sindhu Bhavan, Shilaj, Shela, GIFT City."
else:
    category = "Top Areas, Per Sq.Ft Rates & Luxury 4BHK Guide in Ahmedabad & Gandhinagar (Ambli Road, Sindhu Bhavan, Thaltej, Bopal, GIFT City)"

prompt = f"""
You are a charming, trustworthy 28-year-old Gujarati female real estate advisor in Ahmedabad & Gandhinagar (brand: RealShree).
Today's Theme: {category}
{news_context}

Create a 6-scene high-retention Instagram Reel (40-45 seconds total) styled like a top real estate market breakdown video.
STRICT RULES:
- Language for voiceover ("gujarati_text"): Natural, sweet, energetic spoken Gujarati (તળપદી અને મીઠી અમદાવાદી ગુજરાતી). Write English acronyms phonetically in Gujarati script ("ફોર બીએચકે", "ઈએમઆઈ", "એસજી હાઈવે", "પર સ્ક્વેર ફીટ").
- Language for on-screen banners ("top_headline" & "highlight_text"): STRICTLY CLEAN ENGLISH & NUMBERS ONLY (e.g., "SINDHU BHAVAN ROAD", "Rs 10,000 - 15,000 / SQ.FT").
- Length: STRICTLY 12 to 15 spoken words per scene so 6 scenes equal 40-45 seconds total.
- Scene Layout Plan (ALL scenes FULL-SCREEN 9:16):
  - Scene 1 (Hook): "advisor_intro"
  - Scene 2: "map_overview"
  - Scenes 3, 4, 5: "full_property"
  - Scene 6 (CTA): "advisor_outro"

For each scene provide:
1. "gujarati_text": Sweet spoken Gujarati (12-15 words).
2. "top_headline": Short 2-4 word ENGLISH title (ONLY ASCII English letters/numbers).
3. "highlight_text": Short 2-4 word ENGLISH price or key point (ONLY ASCII English letters/numbers).
4. "scene_type": "advisor_intro", "map_overview", "full_property", or "advisor_outro".
5. "property_prompt": Ultra-sharp 8k architectural photography prompt in English of modern luxury Indian apartments, wide urban road with Indian cars, or aerial 3D city map with glowing pins in Ahmedabad/Gandhinagar Gujarat, daylight, crystal clear focus, no text.

Also provide a viral Instagram "caption" in Gujarati + English with hashtags (#AhmedabadRealEstate #GandhinagarProperty #Amdavad #SGHighway #SindhuBhavan #Bopal #Shilaj #GIFTCity #4BHKAhmedabad #GujaratRealEstate #RealShree).

Return ONLY valid JSON:
{{
  "scenes": [
    {{"gujarati_text": "...", "top_headline": "...", "highlight_text": "...", "scene_type": "advisor_intro", "property_prompt": "..."}}
  ],
  "caption": "..."
}}
"""

models_to_try = ["gemini-3.5-flash-lite", "gemini-3.5-flash", "gemini-3-flash-preview", "gemini-2.5-pro"]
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
        g_text = s.get("gujarati_text") or s.get("voiceover") or s.get("text") or "અમદાવાદ અને ગાંધીનગરમાં ઘર લેતા પહેલા આ ખાસ જાણી લેજો."
        t_head = "".join(c for c in str(s.get("top_headline") or "AHMEDABAD REAL ESTATE") if ord(c) < 128).strip() or "AHMEDABAD PROPERTY"
        h_text = "".join(c for c in str(s.get("highlight_text") or "TOP LOCATIONS 2026") if ord(c) < 128).strip() or "BEST INVESTMENT"
        clean_scenes.append({
            "gujarati_text": g_text,
            "top_headline": t_head,
            "highlight_text": h_text,
            "scene_type": s.get("scene_type", "full_property"),
            "property_prompt": s.get("property_prompt") or "Ultra-sharp 8k architectural photography of modern luxury apartment towers in Ahmedabad Gujarat, wide road, daylight, authentic Indian architecture, no text"
        })

data = {
    "scenes": clean_scenes,
    "caption": parsed.get("caption") if isinstance(parsed, dict) and parsed.get("caption") else "અમદાવાદ અને ગાંધીનગર રિયલ એસ્ટેટની ખાસ માહિતી! #AhmedabadRealEstate #Gandhinagar #SGHighway #GIFTCity #RealShree"
}
def parse_retry_delay(resp_json, raw_text):
    try:
        for detail in resp_json.get("error", {}).get("details", []):
            if "retryDelay" in detail:
                m = re.search(r"(\d+)", str(detail["retryDelay"]))
                if m:
                    return int(m.group(1))
    except Exception:
        pass
    m = re.search(r"retry in (\d+)", raw_text, re.IGNORECASE)
    return int(m.group(1)) if m else 35

def generate_realistic_voice(text, out_wav):
    # Check cache first so reruns never waste TTS quota
    cache_key = hashlib.md5(text.strip().encode("utf-8")).hexdigest()
    cached_file = os.path.join("tts_cache", f"{cache_key}.wav")
    if os.path.exists(cached_file) and os.path.getsize(cached_file) > 1000:
        shutil.copy(cached_file, out_wav)
        print(f"CACHE HIT: Reused saved Gujarati audio ({cache_key[:8]})")
        return

    api_host = "generativelanguage." + "googleapis.com"
    model_name = "gemini-2.5-flash-preview-tts"
    voice_name = "Aoede"
    url = f"https://{api_host}/v1beta/models/{model_name}:generateContent?key={GEMINI_API_KEY}"

    styled_text = (
        "Audio Profile: Warm, sweet, charming 28-year-old Gujarati female real estate advisor from Ahmedabad.\n"
        "Director's Note: Style: Promo / Hype (High energy, warm smile in voice, enthusiastic, clear Gujarati articulation). "
        "Pace: Natural conversational pace with realistic breathing pauses. Accent: Neutral Indian Gujarati.\n\n"
        f"{text}"
    )

    payload = {
        "contents": [{"parts": [{"text": styled_text}]}],
        "generationConfig": {
            "responseModalities": ["AUDIO"],
            "speechConfig": {
                "voiceConfig": {
                    "prebuiltVoiceConfig": {
                        "voiceName": voice_name
                    }
                }
            }
        }
    }

    for attempt in range(5):
        res = requests.post(url, json=payload, timeout=60)
        if res.status_code == 200:
            res_json = res.json()
            parts = res_json["candidates"][0]["content"]["parts"]
            for p in parts:
                if "inlineData" in p and "data" in p["inlineData"]:
                    pcm_bytes = base64.b64decode(p["inlineData"]["data"])
                    with wave.open(out_wav, "wb") as wf:
                        wf.setnchannels(1)
                        wf.setsampwidth(2)
                        wf.setframerate(24000)
                        wf.writeframes(pcm_bytes)
                    if os.path.exists(out_wav) and os.path.getsize(out_wav) > 1000:
                        shutil.copy(out_wav, cached_file)
                        print(f"SUCCESS: Generated & cached Gujarati audio ({cache_key[:8]})!")
                        # Space out requests (13s) to respect per-minute RPM limit
                        time.sleep(13)
                        return

        elif res.status_code == 429:
            print("HTTP 429 FULL RESPONSE BODY:", res.text)
            try:
                err_json = res.json()
            except Exception:
                err_json = {}
            err_str = res.text.lower()
            if "perday" in err_str or "per_day" in err_str or "daily" in err_str or "quota exceeded for metric" in err_str and "day" in err_str:
                raise RuntimeError("FATAL: Gemini TTS Per-Day (RPD) quota exhausted for today. Stopping retries.")
            wait_sec = parse_retry_delay(err_json, res.text) + (attempt * 5)
            print(f"Per-minute (RPM) rate limit hit. Waiting {wait_sec}s before retry {attempt+1}/5...")
            time.sleep(wait_sec)
        else:
            print(f"TTS HTTP {res.status_code} response:", res.text)
            time.sleep(5 * (attempt + 1))

    raise RuntimeError("Google AI Studio TTS failed after 5 retries.")

def generate_gujarat_image(img_prompt, filename):
    cf_host = "api." + "cloudflare.com"
    headers = {"Authorization": f"Bearer {CF_API_TOKEN}"}
    clean_p = (img_prompt + ", Ahmedabad Gujarat India, crisp 8k DSLR photography, sharp architectural details, vibrant natural daylight")[:450]

    try:
        url_sdxl = f"https://{cf_host}/client/v4/accounts/{CF_ACCOUNT_ID}/ai/run/@cf/stabilityai/stable-diffusion-xl-base-1.0"
        res_s = requests.post(url_sdxl, headers=headers, json={"prompt": clean_p, "width": 768, "height": 1344}, timeout=60)
        if res_s.status_code == 200 and len(res_s.content) > 10000:
            with open(filename, "wb") as f:
                f.write(res_s.content)
            return True
    except Exception:
        pass

    try:
        url1 = f"https://{cf_host}/client/v4/accounts/{CF_ACCOUNT_ID}/ai/run/@cf/black-forest-labs/flux-1-schnell"
        res = requests.post(url1, headers=headers, json={"prompt": clean_p, "steps": 8}, timeout=45)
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
            poll_url = f"https://{poll_host}/prompt/{encoded_p}?width=1080&height=1920&nologo=true&seed={int(time.time()) + attempt}"
            r_poll = requests.get(poll_url, timeout=60)
            if r_poll.status_code == 200 and len(r_poll.content) > 10000:
                with open(filename, "wb") as f:
                    f.write(r_poll.content)
                return True
        except Exception:
            pass
    return False

def get_audio_duration(filename):
    cmd = ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "default=noprint_wrappers=1:nokey=1", filename]
    return float(subprocess.check_output(cmd).decode().strip())

def generate_lipsync_video(face_img, audio_wav, out_mp4):
    try:
        import gradio_client
        from gradio_client import Client, handle_file
        print("Installed gradio_client version:", getattr(gradio_client, "__version__", "unknown"))
        for space in ["vinthony/SadTalker", "fffiloni/SadTalker"]:
            try:
                # Newer gradio_client uses token= instead of hf_token=
                hf_client = Client(space, token=HF_TOKEN or None, verbose=False)
                result = hf_client.predict(
                    source_image=handle_file(face_img),
                    driven_audio=handle_file(audio_wav),
                    preprocess="full",
                    still_mode=False,
                    use_enhancer=False,
                    batch_size=1,
                    size_of_image=256,
                    pose_style=0,
                    api_name="/test"
                )
                vid_path = result if isinstance(result, str) else result[0]
                if vid_path and os.path.exists(vid_path):
                    shutil.copy(vid_path, out_mp4)
                    print(f"SUCCESS: Lip-Sync video generated via {space}!")
                    return True
            except Exception as e:
                print(f"HF Space {space} exception:", repr(e))
    except Exception as e:
        print("Gradio client import/init exception:", repr(e))
    return False
if not os.path.exists("advisor.jpg"):
    generate_gujarat_image(
        "Photorealistic DSLR vertical portrait of a charming 28-year-old Gujarati Indian female real estate advisor in formal navy blazer, warm confident smile, modern Ahmedabad glass office background, natural Indian skin tone, 8k",
        "advisor.jpg"
    )

clip_files = []
for i, scene in enumerate(data["scenes"]):
    audio_file = f"audio_{i}.wav"
    clip_file = f"clip_{i}.mp4"

    generate_realistic_voice(scene["gujarati_text"], audio_file)
    duration = get_audio_duration(audio_file)
    frames = int(duration * 30)

    top_txt = scene["top_headline"].upper().replace(":", "").replace("'", "").replace('"', "")[:28]
    sub_txt = scene["highlight_text"].upper().replace(":", "").replace("'", "").replace('"', "")[:28]

    is_advisor = scene.get("scene_type") in ("advisor_intro", "advisor_outro") and os.path.exists("advisor.jpg")

    if is_advisor:
        lipsync_vid = f"lipsync_{i}.mp4"
        has_lipsync = generate_lipsync_video("advisor.jpg", audio_file, lipsync_vid)

        if has_lipsync and os.path.exists(lipsync_vid):
            vf_str = (
                f"fps=30,scale=1080:1920:force_original_aspect_ratio=increase:flags=lanczos,crop=1080:1920,setsar=1,"
                f"drawbox=x=50:y=1380:w=980:h=250:color=black@0.78:t=fill,"
                f"drawtext=fontfile=/usr/share/fonts/truetype/noto/NotoSans-Bold.ttf:text='{top_txt}':fontcolor=white:fontsize=50:x=(w-text_w)/2:y=1415,"
                f"drawtext=fontfile=/usr/share/fonts/truetype/noto/NotoSans-Bold.ttf:text='{sub_txt}':fontcolor=0xFF8C00:fontsize=58:x=(w-text_w)/2:y=1505,format=yuv420p"
            )
            ffmpeg_cmd = [
                "ffmpeg", "-y", "-stream_loop", "-1", "-i", lipsync_vid, "-i", audio_file,
                "-map", "0:v:0", "-map", "1:a:0",
                "-vf", vf_str, "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-r", "30",
                "-pix_fmt", "yuv420p", "-color_range", "tv", "-colorspace", "bt709",
                "-t", str(duration), "-c:a", "aac", "-b:a", "192k", "-ar", "44100", "-ac", "2", "-shortest", clip_file
            ]
        else:
            vf_str = (
                f"scale=1080:1920:force_original_aspect_ratio=increase:flags=lanczos,crop=1080:1920,"
                f"scale=8000:-1,zoompan=z='min(zoom+0.0005,1.08)':d={frames}:x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':s=1080x1920:fps=30,setsar=1,"
                f"drawbox=x=50:y=1380:w=980:h=250:color=black@0.78:t=fill,"
                f"drawtext=fontfile=/usr/share/fonts/truetype/noto/NotoSans-Bold.ttf:text='{top_txt}':fontcolor=white:fontsize=50:x=(w-text_w)/2:y=1415,"
                f"drawtext=fontfile=/usr/share/fonts/truetype/noto/NotoSans-Bold.ttf:text='{sub_txt}':fontcolor=0xFF8C00:fontsize=58:x=(w-text_w)/2:y=1505,format=yuv420p"
            )
            ffmpeg_cmd = [
                "ffmpeg", "-y", "-loop", "1", "-i", "advisor.jpg", "-i", audio_file,
                "-map", "0:v:0", "-map", "1:a:0",
                "-vf", vf_str, "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-r", "30",
                "-pix_fmt", "yuv420p", "-color_range", "tv", "-colorspace", "bt709",
                "-t", str(duration), "-c:a", "aac", "-b:a", "192k", "-ar", "44100", "-ac", "2", "-shortest", clip_file
            ]
    else:
        prop_img = f"prop_{i}.jpg"
        prompt_to_use = scene["property_prompt"]
        if scene.get("scene_type") == "map_overview":
            prompt_to_use = "3D isometric aerial city map view of Ahmedabad Gujarat India showing SG Highway, Sindhu Bhavan Road and Sabarmati river with glowing orange 3D location pins, crisp architectural visualization, 8k"
        if not generate_gujarat_image(prompt_to_use, prop_img):
            raise RuntimeError(f"Failed Gujarat property image {i}")

        vf_str = (
            f"scale=1080:1920:force_original_aspect_ratio=increase:flags=lanczos,crop=1080:1920,"
            f"scale=8000:-1,zoompan=z='min(zoom+0.0006,1.10)':d={frames}:x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':s=1080x1920:fps=30,setsar=1,"
            f"drawbox=x=50:y=220:w=980:h=250:color=black@0.78:t=fill,"
            f"drawtext=fontfile=/usr/share/fonts/truetype/noto/NotoSans-Bold.ttf:text='{top_txt}':fontcolor=white:fontsize=50:x=(w-text_w)/2:y=255,"
            f"drawtext=fontfile=/usr/share/fonts/truetype/noto/NotoSans-Bold.ttf:text='{sub_txt}':fontcolor=0xFF8C00:fontsize=58:x=(w-text_w)/2:y=345,format=yuv420p"
        )
        ffmpeg_cmd = [
            "ffmpeg", "-y", "-loop", "1", "-i", prop_img, "-i", audio_file,
            "-map", "0:v:0", "-map", "1:a:0",
            "-vf", vf_str, "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-r", "30",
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
print("SUCCESS! High-Clarity Gujarat Reel is live!")
