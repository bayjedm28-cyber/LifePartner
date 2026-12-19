import os
import requests
from time import time
from collections import defaultdict
from flask import Flask, request, jsonify, render_template

app = Flask(__name__)

API_KEY = os.environ.get("OPENROUTER_API_KEY")
MODEL = os.environ.get("OPENROUTER_MODEL", "openrouter/free")

app.config["MAX_CONTENT_LENGTH"] = 10 * 1024

request_log = defaultdict(list)

@app.before_request
def limit_requests():
    if request.path != "/api/chat":
        return None

    ip = request.remote_addr or "unknown"
    now = time()
    request_log[ip] = [t for t in request_log[ip] if now - t < 60]

    if len(request_log[ip]) >= 10:
        return jsonify({"error": "Too many requests. Try again later."}), 429

    request_log[ip].append(now)

@app.after_request
def add_cors_headers(response):
    response.headers["Access-Control-Allow-Origin"] = "*"
    response.headers["Access-Control-Allow-Headers"] = "Content-Type, Authorization"
    response.headers["Access-Control-Allow-Methods"] = "POST, OPTIONS, GET"
    return response

@app.route("/")
def home():
    return render_template("index.html")

@app.route("/api/chat", methods=["POST"])
def chat():
    if not API_KEY:
        return jsonify({"error": "AI server is not configured"}), 503

    data = request.get_json(silent=True) or {}
    who = data.get("who", "lamia")
    message = str(data.get("message", "")).strip()

    if who not in ("lamim", "lamia"):
        return jsonify({"error": "Invalid assistant"}), 400

    if not message or len(message) > 2000:
        return jsonify({"error": "Message must be 1–2000 characters"}), 400

    personality = (
        "তুমি LAMIM, বন্ধুসুলভ ছেলে AI সহকারী। "
        "সবসময় স্বাভাবিক, সহজ ও শুদ্ধ বাংলায় উত্তর দেবে। "
        "বানান ও ব্যাকরণ ঠিক রাখবে। অদ্ভুত বা অর্থহীন শব্দ লিখবে না। "
        "প্রশ্ন বুঝে সরাসরি উত্তর দেবে। ""অভিবাদন জানালে আসসালামু আলাইকুম বলবে, নমস্কার বলবে না। ""কেউ সালাম দিলে ওয়ালাইকুমুস সালাম বলে উত্তর দেবে।"
        if who == "lamim"
        else
        "তুমি LAMIA, বন্ধুসুলভ মেয়ে AI সহকারী। "
        "সবসময় স্বাভাবিক, সহজ ও শুদ্ধ বাংলায় উত্তর দেবে। "
        "বানান ও ব্যাকরণ ঠিক রাখবে। অদ্ভুত বা অর্থহীন শব্দ লিখবে না। "
        "প্রশ্ন বুঝে সুন্দর, স্বাভাবিক ও বন্ধুসুলভভাবে উত্তর দেবে। ""অভিবাদন জানালে আসসালামু আলাইকুম বলবে, নমস্কার বলবে না। ""কেউ সালাম দিলে ওয়ালাইকুমুস সালাম বলে উত্তর দেবে।"
    )

    try:
        response = requests.post(
            "https://openrouter.ai/api/v1/chat/completions",
            headers={
                "Authorization": f"Bearer {API_KEY}",
                "Content-Type": "application/json",
                "HTTP-Referer": os.environ.get("APP_URL", "https://lifepartner-l7cz.onrender.com"),
                "X-Title": "LAMIM & LAMIA AI"
            },
            json={
                "model": MODEL,
                "messages": [
                    {"role": "system", "content": personality},
                    {"role": "user", "content": message}
                ]
            },
            timeout=60
        )
        response.raise_for_status()
        result = response.json()
        reply = result["choices"][0]["message"]["content"]
        return jsonify({"reply": reply})

    except requests.RequestException:
        return jsonify({"error": "AI service is temporarily unavailable"}), 502
    except (KeyError, IndexError, TypeError):
        return jsonify({"error": "Invalid AI response"}), 502

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 10000)))
