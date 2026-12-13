
import os
import tempfile

from dotenv import load_dotenv
from flask import Flask, jsonify, request, send_from_directory
from google import genai

load_dotenv()

app = Flask(__name__, static_folder="static")
app.config["MAX_CONTENT_LENGTH"] = 200 * 1024 * 1024  # batas upload 200 MB

# API key dibaca dari env GEMINI_API_KEY
client = genai.Client(http_options={"api_version": "v1beta"})

MODEL = "gemini-transcribe-1"


@app.get("/")
def index():
    return send_from_directory("static", "index.html")


@app.post("/api/transcribe")
def transcribe():
    file = request.files.get("audio")
    if not file or not file.filename:
        return jsonify(error="Pilih file audio dulu."), 400

    mode = request.form.get("mode", "smart")      # "smart" atau "verbatim"
    language = request.form.get("language", "")   # "" = deteksi otomatis

    config = {"mode": mode if mode in ("smart", "verbatim") else "smart"}
    transcription_config = {"mode": config["mode"]}
    if language:
        transcription_config["language_codes"] = [language]

    suffix = os.path.splitext(file.filename)[1] or ".mp3"
    tmp_path = None
    try:
        with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
            file.save(tmp.name)
            tmp_path = tmp.name

        audio_file = client.files.upload(file=tmp_path)

        response = client.interactions.create(
            model=MODEL,
            input=[
                {
                    "type": "audio",
                    "uri": audio_file.uri,
                    "mime_type": audio_file.mime_type,
                }
            ],
            generation_config={"transcription_config": transcription_config},
        )
        return jsonify(text=response.output_text)

    except Exception as e:
        app.logger.exception("Transkripsi gagal")
        return jsonify(error=f"Transkripsi gagal: {e}"), 500
    finally:
        if tmp_path and os.path.exists(tmp_path):
            os.remove(tmp_path)


if __name__ == "__main__":
    app.run(debug=True, port=5000)
