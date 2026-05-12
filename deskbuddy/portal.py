from flask import Flask, request, redirect, send_from_directory, render_template_string, jsonify

from .config_store import load_config, save_config, PHOTOS_DIR
from .display import local_ip

PAGE = """
<!doctype html>
<html>
<head>
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>DeskBuddy Pi</title>
<style>
body{margin:0;font-family:Segoe UI,Arial,sans-serif;background:#08111f;color:#eaf6ff;}
.wrap{max-width:720px;margin:0 auto;padding:22px;}
.card{background:linear-gradient(145deg,#101d35,#0c1528);border:1px solid rgba(99,214,255,.25);border-radius:18px;padding:18px;box-shadow:0 12px 35px rgba(0,0,0,.35)}
h1{color:#63d6ff;margin:0 0 16px}.muted{color:#93aeca;font-size:13px}label{display:block;margin-top:12px;color:#9fc8ff}input,select{width:100%;box-sizing:border-box;padding:11px;border-radius:10px;border:1px solid #28496d;background:#07101d;color:#fff}button{margin-top:14px;padding:12px 16px;border:0;border-radius:12px;background:linear-gradient(90deg,#63d6ff,#a78bfa);font-weight:700;color:#061020}.row{display:grid;grid-template-columns:1fr 1fr;gap:10px}.photos img{max-width:110px;border-radius:10px;margin:8px;border:1px solid #24415e}.btnrow{display:flex;gap:8px;flex-wrap:wrap}.danger{background:linear-gradient(90deg,#ff7b7b,#ffc266)}
</style>
</head>
<body><div class="wrap"><div class="card">
<h1>DeskBuddy Pi</h1>
<p class="muted">Portal: http://{{ip}}:5000</p>
<form method="post" action="/config" enctype="multipart/form-data">
<div class="row"><div><label>City</label><input name="city" value="{{cfg.city}}"></div><div><label>Country</label><input name="country" value="{{cfg.country}}"></div></div>
<label>OpenWeather API Key</label><input name="api_key" value="{{cfg.api_key}}">
<label>Photo interval seconds</label><input type="number" min="3" max="300" name="photo_interval_seconds" value="{{cfg.photo_interval_seconds}}">
<label>Display mode</label><select name="mode"><option value="clock" {% if cfg.mode=='clock' %}selected{% endif %}>Clock</option><option value="weather" {% if cfg.mode=='weather' %}selected{% endif %}>Weather</option><option value="photobooth" {% if cfg.mode=='photobooth' %}selected{% endif %}>PhotoBooth</option></select>
<label>Upload photos</label><input type="file" name="photos" multiple accept="image/*">
<button type="submit">Save Configuration</button>
</form>
<form method="post" action="/mode" class="btnrow"><button name="mode" value="clock">Clock</button><button name="mode" value="weather">Weather</button><button name="mode" value="photobooth">PhotoBooth</button></form>
<form method="post" action="/clear_photos"><button class="danger" type="submit">Clear Photos</button></form>
<div class="photos">{% for p in photos %}<img src="/photos/{{p}}" title="{{p}}">{% endfor %}</div>
</div></div></body></html>
"""


def create_portal_app(state, display, photobooth):
    app = Flask(__name__)

    @app.route("/")
    def index():
        cfg = load_config()
        photos = [p.name for p in photobooth.photo_files()]
        return render_template_string(PAGE, cfg=cfg, photos=photos, ip=local_ip())

    @app.route("/config", methods=["POST"])
    def update_config():
        cfg = load_config()
        for key in ["city", "country", "api_key", "photo_interval_seconds", "mode"]:
            if key in request.form:
                val = request.form.get(key)
                if key == "photo_interval_seconds":
                    try:
                        val = max(3, min(300, int(val)))
                    except Exception:
                        val = 10
                cfg[key] = val
        save_config(cfg)
        state["mode"] = cfg.get("mode", "clock")

        for f in request.files.getlist("photos"):
            photobooth.save_uploaded_photo(f)

        return redirect("/")

    @app.route("/mode", methods=["POST"])
    def mode():
        m = request.form.get("mode", "clock")
        cfg = load_config()
        cfg["mode"] = m
        save_config(cfg)
        state["mode"] = m
        return redirect("/")

    @app.route("/clear_photos", methods=["POST"])
    def clear_photos():
        for p in photobooth.photo_files():
            try:
                p.unlink()
            except Exception:
                pass
        return redirect("/")

    @app.route("/photos/<name>")
    def photos(name):
        return send_from_directory(PHOTOS_DIR, name)

    @app.route("/api/status")
    def api_status():
        return jsonify({"ip": local_ip(), "config": load_config(), "photos": [p.name for p in photobooth.photo_files()]})

    return app
