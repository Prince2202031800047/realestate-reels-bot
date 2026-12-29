import os
import json
import time
import wave
import shutil
import base64
import random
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
    category = "Top Areas, Square Feet Rates & Luxury 4BHK Guide in Ahmedabad & Gandhinagar (Ambli Road, Sindhu Bhavan, Thaltej, Bopal, GIFT City)"

prompt = f"""
You are a charming, trustworthy 28-year-old Gujarati female real estate advisor in Ahmedabad & Gandhinagar (brand: RealShree).
Today's Theme: {category}
{news_context}

Create a 7-scene high-retention Instagram Reel (40-45 seconds total) styled like a top real estate market breakdown video.
STRICT RULES:
- Language: Natural, engaging spoken Amdavadi/Gujarati (તળપદી અને મીઠી બોલચાલની ભાષા — e.g., "નમસ્કાર અમદાવાદ, આ પાંચ એરિયામાં પ્રોપર્ટીના ભાવ સૌથી વધારે છે...").
- Write English acronyms phonetically in Gujarati script so TTS speaks cleanly: write "ફોર બીએચકે" instead of "4BHK", "ઈએમઆઈ" instead of "EMI", "એસજી હાઈવે" instead of "SG Highway", "પર સ્ક્વેર ફીટ" instead of "per sq.ft".
- Length: STRICTLY 10 to 13 spoken words per scene so total video is 40-45 seconds.
- Scene Layout Plan (ALL scenes must be FULL-SCREEN 9:16, NO split screen):
  - Scene 1 (Hook): "advisor_intro" (Full-screen female advisor in modern Ahmedabad office speaking the hook).
  - Scenes 2 to 6: "full_property" (Full-screen luxury apartments, wide roads, rates/areas in Ahmedabad & Gandhinagar, Gujarat).
  - Scene 7 (CTA): "advisor_outro" (Full-screen female advisor asking viewers to comment their favorite area & follow).

For each scene provide:
1. "gujarati_text": Sweet spoken Gujarati (10-13 words, use commas and '...' for natural pauses).
2. "top_headline": Short 2-4 word white title (e.g., "AHMEDABAD TOP AREAS", "SINDHU BHAVAN ROAD").
3. "highlight_text": Short 2-3 word orange/gold price or key takeaway (e.g., "₹9,000 - ₹11,000", "CHECK RERA FIRST").
4. "scene_type": "advisor_intro", "full_property", or "advisor_outro".
5. "property_prompt": Ultra-photorealistic DSLR architectural photo prompt in English of modern luxury Indian apartments, wide urban road with Indian cars, or 4BHK interior in Ahmedabad or Gandhinagar Gujarat in daylight, authentic Gujarat architecture, 8k, no text.

Also provide a viral Instagram "caption" in Gujarati + English with a comment question and trending Gujarat real estate hashtags (#AhmedabadRealEstate #GandhinagarProperty #Amdavad #SGHighway #SindhuBhavan #Bopal #Shilaj #GIFTCity #4BHKAhmedabad #GujaratRealEstate #RealShree).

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
        clean_scenes.append({
            "gujarati_text": g_text,
            "top_headline": s.get("top_headline") or s.get("screen_headline") or "GUJARAT REAL ESTATE",
            "highlight_text": s.get("highlight_text") or "AHMEDABAD & GANDHINAGAR",
            "scene_type": s.get("scene_type", "full_property"),
            "property_prompt": s.get("property_prompt") or "Ultra-photorealistic modern luxury Indian apartment building in Ahmedabad Gujarat, wide road, daylight, authentic Gujarat architecture, 8k, no text"
        })

data = {
    "scenes": clean_scenes,
    "caption": parsed.get("caption") if isinstance(parsed, dict) and parsed.get("caption") else "અમદાવાદ અને ગાંધીનગર રિયલ એસ્ટેટની ખાસ માહિતી! #AhmedabadRealEstate #Gandhinagar #SGHighway #GIFTCity #RealShree"
}
def generate_realistic_voice(text, out_wav):
    api_host = "generativelanguage." + "googleapis.com"
    tts_models = ["gemini-2.5-flash-preview-tts", "gemini-2.5-pro-preview-tts"]
    voices = ["Aoede", "Zephyr", "Kore"]

    styled_text = (
        "Audio Profile: Warm, sweet, charming 28-year-old Gujarati female real estate advisor from Ahmedabad.\n"
        "Director's Note: Style: Promo / Hype (High energy, warm smile in voice, enthusiastic, clear Gujarati articulation). "
        "Pace: Natural conversational pace with realistic breathing pauses. Accent: Neutral Indian Gujarati.\n\n"
        f"{text}"
    )

    for model_name in tts_models:
        url = f"https://{api_host}/v1beta/models/{model_name}:generateContent?key={GEMINI_API_KEY}"
        for v_name in voices:
            for attempt in range(3):
                payload = {
                    "contents": [{"parts": [{"text": styled_text}]}],
                    "generationConfig": {
                        "responseModalities": ["AUDIO"],
                        "speechConfig": {
                            "voiceConfig": {
                                "prebuiltVoiceConfig": {
                                    "voiceName": v_name
                                }
                            }
                        }
                    }
                }
                try:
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
                                    print(f"SUCCESS: 100% Real Human Gujarati Voice ({model_name} - {v_name})!")
                                    return
                    else:
                        print(f"TTS {model_name}/{v_name} status {res.status_code}:", res.text[:200])
                except Exception as e:
                    print(f"TTS {model_name}/{v_name} error:", e)
                time.sleep(4)

    raise RuntimeError("Google AI Studio TTS failed after all retries.")

def generate_gujarat_image(img_prompt, filename):
    cf_host = "api." + "cloudflare.com"
    headers = {"Authorization": f"Bearer {CF_API_TOKEN}"}
    clean_p = (img_prompt + ", Ahmedabad Gujarat India, authentic Indian urban architecture, natural daylight, 8k DSLR")[:450]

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
            poll_url = f"https://{poll_host}/prompt/{encoded_p}?width=768&height=1344&nologo=true&seed={int(time.time()) + attempt}"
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
            r_pb = requests.get(f"https://{pb_host}/api/", params={"key": PIXABAY_API_KEY, "q": "india modern building architecture", "image_type": "photo", "per_page": 10}, timeout=30).json()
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
        for space in ["vinthony/SadTalker", "fffiloni/SadTalker"]:
            try:
                hf_client = Client(space, hf_token=HF_TOKEN or None, verbose=False)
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
                    print(f"SUCCESS: Lip-Sync generated via {space}!")
                    return True
            except Exception as e:
                print(f"HF {space} error:", e)
    except Exception as e:
        print("Gradio error:", e)
    return False
if not os.path.exists("advisor.jpg"):
    generate_gujarat_image(
        "Photorealistic DSLR vertical portrait of a charming 28-year-old Gujarati Indian female real estate advisor in formal navy blazer, warm confident smile, modern Ahmedabad glass office background, natural Indian skin tone, 9:16 portrait, 8k",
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
            # Full-screen advisor with Lip-Sync + clean bottom gradient & bold White + Orange captions
            vf_str = (
                f"fps=30,scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,setsar=1,"
                f"drawbox=x=0:y=1380:w=1080:h=340:color=black@0.65:t=fill,"
                f"drawtext=fontfile=/usr/share/fonts/truetype/noto/NotoSans-Bold.ttf:text='{top_txt}':fontcolor=white:fontsize=54:x=(w-text_w)/2:y=1430,"
                f"drawtext=fontfile=/usr/share/fonts/truetype/noto/NotoSans-Bold.ttf:text='{sub_txt}':fontcolor=0xFF8C00:fontsize=62:x=(w-text_w)/2:y=1520,format=yuv420p"
            )
            ffmpeg_cmd = [
                "ffmpeg", "-y", "-stream_loop", "-1", "-i", lipsync_vid, "-i", audio_file,
                "-map", "0:v:0", "-map", "1:a:0",
                "-vf", vf_str, "-c:v", "libx264", "-preset", "medium", "-crf", "19", "-r", "30",
                "-pix_fmt", "yuv420p", "-color_range", "tv", "-colorspace", "bt709",
                "-t", str(duration), "-c:a", "aac", "-b:a", "192k", "-ar", "44100", "-ac", "2", "-shortest", clip_file
            ]
        else:
            # Smooth, rock-steady gentle zoom on full-screen advisor (NO shaky/dancing motion)
            vf_str = (
                f"scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,"
                f"zoompan=z='min(zoom+0.0008,1.12)':d={frames}:x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':s=1080x1920:fps=30,setsar=1,"
                f"drawbox=x=0:y=1380:w=1080:h=340:color=black@0.65:t=fill,"
                f"drawtext=fontfile=/usr/share/fonts/truetype/noto/NotoSans-Bold.ttf:text='{top_txt}':fontcolor=white:fontsize=54:x=(w-text_w)/2:y=1430,"
                f"drawtext=fontfile=/usr/share/fonts/truetype/noto/NotoSans-Bold.ttf:text='{sub_txt}':fontcolor=0xFF8C00:fontsize=62:x=(w-text_w)/2:y=1520,format=yuv420p"
            )
            ffmpeg_cmd = [
                "ffmpeg", "-y", "-loop", "1", "-i", "advisor.jpg", "-i", audio_file,
                "-map", "0:v:0", "-map", "1:a:0",
                "-vf", vf_str, "-c:v", "libx264", "-preset", "medium", "-crf", "19", "-r", "30",
                "-pix_fmt", "yuv420p", "-color_range", "tv", "-colorspace", "bt709",
                "-t", str(duration), "-c:a", "aac", "-b:a", "192k", "-ar", "44100", "-ac", "2", "-shortest", clip_file
            ]
    else:
        prop_img = f"prop_{i}.jpg"
        if not generate_gujarat_image(scene["property_prompt"], prop_img):
            raise RuntimeError(f"Failed Gujarat property image {i}")

        # Smooth cinematic push-in zoom (NO shaking) + bold White & Orange overlay captions
        vf_str = (
            f"scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,"
            f"zoompan=z='min(zoom+0.001,1.15)':d={frames}:x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':s=1080x1920:fps=30,setsar=1,"
            f"drawbox=x=0:y=220:w=1080:h=260:color=black@0.65:t=fill,"
            f"drawtext=fontfile=/usr/share/fonts/truetype/noto/NotoSans-Bold.ttf:text='{top_txt}':fontcolor=white:fontsize=54:x=(w-text_w)/2:y=255,"
            f"drawtext=fontfile=/usr/share/fonts/truetype/noto/NotoSans-Bold.ttf:text='{sub_txt}':fontcolor=0xFF8C00:fontsize=62:x=(w-text_w)/2:y=345,format=yuv420p"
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
print("SUCCESS! Full-Screen Gujarat Real Estate Reel is live!")
