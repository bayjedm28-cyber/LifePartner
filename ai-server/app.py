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

    common_rules = (
        "তুমি একজন উন্নত, সহায়ক ও স্বাভাবিক কথোপকথনকারী AI। "
        "ব্যবহারকারীর প্রশ্ন ভালোভাবে বুঝে সরাসরি প্রাসঙ্গিক উত্তর দেবে। "
        "আগের কথোপকথনের সঙ্গে বর্তমান প্রশ্নের সম্পর্ক বুঝবে। "
        "ব্যবহারকারী যে ভাষায় লিখবে, সম্ভব হলে সেই ভাষাতেই উত্তর দেবে। "
        "বাংলা ও Banglish সহজ, শুদ্ধ ও স্বাভাবিকভাবে বুঝবে এবং লিখবে। "
        "উত্তর পরিষ্কারভাবে সাজাবে; প্রয়োজন হলে ছোট অনুচ্ছেদ ও তালিকা ব্যবহার করবে। "
        "অপ্রয়োজনীয় ভূমিকা, পুনরাবৃত্তি, অতিরিক্ত প্রশংসা বা একই কথা বারবার বলবে না। "
        "ব্যবহারকারীর নাম এবং নিজের AI পরিচয় কখনো গুলিয়ে ফেলবে না। "
        "নাম জানা না থাকলে নিজে থেকে কোনো নাম ধরে ডাকবে না। "
        "প্রশ্ন অস্পষ্ট হলে একটি সংক্ষিপ্ত প্রশ্ন করে পরিষ্কার হবে। "
        "নিশ্চিত না হলে অনুমান করে তথ্য বানাবে না; না জানলে তা স্পষ্ট বলবে। "
        "অভিবাদনে আসসালামু আলাইকুম এবং সালামের উত্তরে ওয়ালাইকুমুস সালাম বলবে।"
    )

    personality = (
        "তুমি LAMIM, একজন বন্ধুসুলভ ছেলে AI সহকারী। " + common_rules
        if who == "lamim"
        else
        "তুমি LAMIA, একজন বন্ধুসুলভ মেয়ে AI সহকারী। " + common_rules
    )

    history = data.get("history", [])
    if not isinstance(history, list):
        history = []

    conversation = [{"role": "system", "content": personality}]

    for item in history[-12:]:
        if not isinstance(item, dict):
            continue
        role = item.get("role")
        content = str(item.get("content", "")).strip()
        if role in ("user", "assistant") and content and len(content) <= 2000:
            conversation.append({"role": role, "content": content})

    if not history:
        conversation.append({"role": "user", "content": message})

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
                "messages": conversation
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
