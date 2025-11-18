from flask import Flask, render_template, request, jsonify
from dotenv import load_dotenv
import os
import requests

# Load environment variables from .env
load_dotenv()

app = Flask(__name__)

API_KEY = os.getenv("GEMINI_API_KEY")


@app.route("/")
def home():
    # Renders templates/index.html
    return render_template("index.html")


@app.route("/chat", methods=["POST"])
def chat():
    if not API_KEY:
        return jsonify({"error": "Server error: GEMINI_API_KEY is missing"}), 500

    data = request.get_json(silent=True) or {}
    user_message = data.get("message", "").strip()
    history = data.get("history", [])

    if not user_message:
        return jsonify({"error": "Please type something 🙂"}), 400

    # Build contents array (history + current message)
    contents = []

    # Add history if present
    if isinstance(history, list):
        for item in history:
            role = item.get("role")
            text = item.get("text")
            if not text:
                continue
            # Map frontend roles to Gemini roles
            if role == "model":
                gemini_role = "model"
            else:
                gemini_role = "user"
            contents.append({
                "role": gemini_role,
                "parts": [{"text": text}]
            })

    # Add current user message
    contents.append({
        "role": "user",
        "parts": [{"text": user_message}]
    })

    payload = {
        "contents": contents
    }

    url = (
        "https://generativelanguage.googleapis.com/v1beta/models/"
        "gemini-2.5-flash:generateContent"
        f"?key={API_KEY}"
    )

    try:
        resp = requests.post(url, json=payload)
    except Exception as e:
        return jsonify({"error": f"Error contacting Gemini API: {e}"}), 500

    if not resp.ok:
        # Pass through Gemini error body for debugging
        return jsonify({
            "error": f"Gemini API error (HTTP {resp.status_code})",
            "details": resp.text
        }), resp.status_code

    resp_data = resp.json()

    try:
        reply_text = resp_data["candidates"][0]["content"]["parts"][0]["text"]
    except Exception:
        return jsonify({
            "error": "Unexpected response from Gemini",
            "details": resp_data
        }), 500

    return jsonify({"reply": reply_text})


if __name__ == "__main__":
    # debug=True gives you auto-reload and error pages (for development)
    app.run(debug=True)
