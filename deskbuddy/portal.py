from flask import Flask, request, redirect, render_template_string, send_from_directory, jsonify
from .config_store import load_config, save_config, PHOTOS_DIR
from .display import local_ip
from .photobooth import MAX_PHOTOS

PAGE = """
<!doctype html><html><head><meta name="viewport" content="width=device-width, initial-scale=1"><title>DeskBuddy Setup</title>
<style>
body{margin:0;padding:24px;font-family:Segoe UI,Arial;background:#0a111f;color:#e8f0ff}.card{max-width:760px;margin:auto;background:#121f36;border:1px solid #26416d;border-radius:18px;padding:22px;box-shadow:0 18px 50px #0008}h1{margin:0 0 12px;color:#63d6ff}h2{color:#63d6ff;font-size:16px;border-top:1px solid #26416d;padding-top:16px}label{display:block;margin-top:12px;color:#a9c3e8}input,select{width:100%;box-sizing:border-box;margin-top:6px;padding:11px;border-radius:10px;border:1px solid #355a8f;background:#0c162a;color:#e8f0ff}button{margin-top:16px;width:100%;padding:12px;border:0;border-radius:12px;background:#33d17a;color:#001b10;font-weight:800}.secondary{background:#1f2f4f;color:#e8f0ff;border:1px solid #355a8f}.tip{background:#0c162a;border:1px solid #0aa223;border-radius:12px;padding:12px;color:#98b5db;font-size:13px}.photos{display:grid;grid-template-columns:repeat(auto-fit,minmax(190px,1fr));gap:12px}.slot{background:#0c162a;border:1px solid #26416d;border-radius:12px;padding:10px}.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(120px,1fr));gap:12px}.grid img{width:100%;border-radius:12px;border:1px solid #355a8f}.danger{background:#7f1d1d;color:#fff;border:1px solid #ef4444}.status{font-size:12px;color:#98b5db;text-align:center;margin-top:14px}.small{font-size:12px;color:#98b5db}
</style></head><body><div class="card"><h1>DeskBuddy Setup</h1><div class="status">Portal: http://{{ip}}:5000</div>
<form method="post" action="/save" enctype="multipart/form-data"><h2>Location & Weather</h2>
<label>City</label><input name="city" value="{{cfg.city}}"><label>Country Code</label><input name="country" value="{{cfg.country}}"><label>OpenWeather API Key</label><input name="api_key" value="{{cfg.api_key}}">
<h2>Clock, Display & Touch</h2><label>Startup View</label><select name="startup_view"><option value="clock" {% if cfg.startup_view=='clock' %}selected{% endif %}>Clock</option><option value="weather" {% if cfg.startup_view=='weather' %}selected{% endif %}>Weather</option><option value="forecast" {% if cfg.startup_view=='forecast' %}selected{% endif %}>3-Day Forecast</option><option value="photobooth" {% if cfg.startup_view=='photobooth' %}selected{% endif %}>Photo Booth</option></select>
<label>Clock Style</label><select name="clock_style"><option value="smart" {% if cfg.clock_style=='smart' %}selected{% endif %}>Smart Clock</option><option value="simple" {% if cfg.clock_style=='simple' %}selected{% endif %}>Simple Clock</option></select>
<label>Brightness %</label><input type="number" min="0" max="100" name="brightness_percent" value="{{cfg.brightness_percent}}"><label>Display Rotation Degrees</label><select name="display_rotate_degrees"><option value="-90" {% if cfg.display_rotate_degrees==-90 %}selected{% endif %}>-90 Portrait</option><option value="0" {% if cfg.display_rotate_degrees==0 %}selected{% endif %}>0</option><option value="90" {% if cfg.display_rotate_degrees==90 %}selected{% endif %}>90</option><option value="180" {% if cfg.display_rotate_degrees==180 %}selected{% endif %}>180</option></select><label>Touch GPIO</label><input type="number" name="touch_gpio" value="{{cfg.touch_gpio}}"><label>Backlight GPIO</label><input type="number" name="backlight_gpio" value="{{cfg.backlight_gpio}}">
<h2>Photo Booth</h2><div class="tip">Upload up to 15 photos. Large originals are resized/cropped on the Raspberry Pi to fit the portrait display. Long tap on clock opens PhotoBooth; long tap again closes it.</div><div class="photos">{% for i in range(1, max_photos + 1) %}<div class="slot"><label>Photo {{i}}</label><input type="file" name="photo{{i}}" accept="image/*"><div class="small">Slot {{i}}</div></div>{% endfor %}</div><label>Slideshow Interval seconds</label><input type="number" min="2" max="120" name="photo_interval_seconds" value="{{cfg.photo_interval_seconds}}"><button type="submit">Save Configuration</button></form>
<form method="post" action="/mode"><button class="secondary" name="view" value="clock">Show Clock</button><button class="secondary" name="view" value="weather">Show Weather</button><button class="secondary" name="view" value="forecast">Show 3-Day Forecast</button><button class="secondary" name="view" value="photobooth">Show Photo Booth</button></form><form method="post" action="/clear_photos"><button class="danger">Clear Photos</button></form><h2>Current Photos: {{photos|length}}</h2>{% if photos %}<div class="grid">{% for p in photos %}<img src="/photos/{{p}}">{% endfor %}</div>{% else %}<div class="tip">No Images to show</div>{% endif %}</div></body></html>
"""


def create_portal_app(state, display, photobooth):
    app = Flask(__name__)

    @app.route('/')
    def index():
        return render_template_string(PAGE, cfg=load_config(), photos=[p.name for p in photobooth.photo_files()], ip=local_ip(), max_photos=MAX_PHOTOS)

    @app.route('/save', methods=['POST'])
    def save():
        cfg = load_config()
        keys = ['city', 'country', 'api_key', 'startup_view', 'clock_style', 'display_rotate_degrees', 'touch_gpio', 'backlight_gpio', 'brightness_percent', 'photo_interval_seconds']
        for key in keys:
            if key in request.form:
                val = request.form.get(key)
                if key in ['display_rotate_degrees', 'touch_gpio', 'backlight_gpio', 'brightness_percent', 'photo_interval_seconds']:
                    try: val = int(val)
                    except Exception: pass
                cfg[key] = val
        save_config(cfg)
        try:
            display.set_brightness(cfg.get('brightness_percent', 85), save=False)
        except Exception:
            pass
        state['view'] = cfg.get('startup_view', 'clock')
        state['menu_open'] = False
        for i in range(1, MAX_PHOTOS + 1):
            f = request.files.get(f'photo{i}')
            if f and f.filename:
                photobooth.save_uploaded_photo(f, slot=i)
        return redirect('/')

    @app.route('/mode', methods=['POST'])
    def mode():
        state['view'] = request.form.get('view', 'clock')
        state['menu_open'] = False
        return redirect('/')

    @app.route('/clear_photos', methods=['POST'])
    def clear():
        photobooth.clear()
        return redirect('/')

    @app.route('/photos/<name>')
    def photo(name):
        return send_from_directory(PHOTOS_DIR, name)

    @app.route('/api/status')
    def status():
        return jsonify({'config': load_config(), 'view': state.get('view'), 'photos': [p.name for p in photobooth.photo_files()]})

    return app
