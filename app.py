"""LabShare: file sharing, chat and a live code clipboard over the lab LAN."""
import os, secrets, socket, time
from pathlib import Path
from threading import Lock
from flask import Flask, abort, jsonify, render_template, request, send_from_directory
from flask_socketio import SocketIO, emit
from werkzeug.utils import secure_filename

PORT = 5000
PIN_ROTATION_SECONDS = 60 * 60
PIN = os.environ.get("LAB_PIN") or f"{secrets.randbelow(10**6):06d}"
ALLOWED_ORIGINS = tuple(
    origin.strip().rstrip("/")
    for origin in os.environ.get("LAB_CORS_ORIGINS", "").split(",")
    if origin.strip()
)
pin_rotation_lock = Lock()
pin_rotation_started = False
UPLOADS = Path(__file__).parent / "uploads"
UPLOADS.mkdir(exist_ok=True)

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 200 * 1024 * 1024  # 200 MB
socketio = SocketIO(
    app,
    async_mode="threading",
    cors_allowed_origins=list(ALLOWED_ORIGINS) or None,
)
messages, clipboard, users = [], {"text": ""}, {}


@app.after_request
def allow_configured_frontend(response):
    origin = request.headers.get("Origin", "").rstrip("/")
    if origin in ALLOWED_ORIGINS:
        response.headers["Access-Control-Allow-Origin"] = origin
        response.headers["Access-Control-Allow-Headers"] = "Content-Type, X-Pin"
        response.headers["Access-Control-Allow-Methods"] = "GET, POST, OPTIONS"
        response.headers.add("Vary", "Origin")
    return response


def rotate_pin_periodically():
    global PIN
    while True:
        socketio.sleep(PIN_ROTATION_SECONDS)
        previous_pin = PIN
        new_pin = previous_pin
        while new_pin == previous_pin:
            new_pin = f"{secrets.randbelow(10**6):06d}"
        PIN = new_pin
        socketio.emit("pin", PIN, to="lab")


def ensure_pin_rotation():
    global pin_rotation_started
    with pin_rotation_lock:
        if not pin_rotation_started:
            socketio.start_background_task(rotate_pin_periodically)
            pin_rotation_started = True


def file_list():
    files = sorted((p for p in UPLOADS.iterdir() if p.is_file()),
                   key=lambda p: p.stat().st_mtime, reverse=True)
    return [{"name": p.name, "size": p.stat().st_size} for p in files]

def check_pin():
    given = request.headers.get("X-Pin") or request.args.get("pin", "")
    if not secrets.compare_digest(given.encode(), PIN.encode()):
        time.sleep(1)  # slows down PIN guessing
        abort(401)

@app.get("/")
def index():
    ensure_pin_rotation()
    return render_template("index.html")


@app.get("/api/pin")
def current_pin():
    ensure_pin_rotation()
    response = jsonify(pin=PIN)
    response.headers["Cache-Control"] = "no-store"
    return response


@app.post("/upload")
def upload():
    check_pin()
    for f in request.files.getlist("files"):
        name = secure_filename(f.filename) or "file"
        target = UPLOADS / name
        if target.exists():  # never overwrite a classmate's file
            target = UPLOADS / f"{target.stem}_{time.time_ns()}{target.suffix}"
        f.save(target)
    socketio.emit("files", file_list(), to="lab")
    return jsonify(ok=True)

@app.get("/files/<path:name>")
def download(name):
    check_pin()
    return send_from_directory(UPLOADS, name, as_attachment=True)

@socketio.on("connect")
def connect(auth):
    auth = auth or {}
    if not secrets.compare_digest(str(auth.get("pin", "")).encode(), PIN.encode()):
        time.sleep(1)
        return False
    ensure_pin_rotation()
    from flask_socketio import join_room
    join_room("lab")
    users[request.sid] = str(auth.get("name", ""))[:20] or "Student"
    emit("init", {"messages": messages, "clipboard": clipboard["text"], "files": file_list()})
    socketio.emit("users", list(users.values()), to="lab")

@socketio.on("disconnect")
def disconnect(*_):
    users.pop(request.sid, None)
    socketio.emit("users", list(users.values()), to="lab")

@socketio.on("chat")
def chat(text):
    text = str(text).strip()[:1000]
    if request.sid in users and text:
        msg = {"name": users[request.sid], "text": text}
        messages.append(msg)
        del messages[:-100]
        socketio.emit("chat", msg, to="lab")

@socketio.on("clipboard")
def update_clipboard(text):
    if request.sid in users:
        clipboard["text"] = str(text)[:50000]
        emit("clipboard", clipboard["text"], to="lab", include_self=False)

def local_ip():
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("10.255.255.255", 1))  # sends nothing; picks the LAN interface
        return s.getsockname()[0]
    except OSError:
        return "127.0.0.1"
    finally:
        s.close()

if __name__ == "__main__":
    ensure_pin_rotation()
    print(f"\n  Open on any lab PC:  http://{local_ip()}:{PORT}\n  Room PIN:            {PIN}\n")
    socketio.run(app, host="0.0.0.0", port=PORT, allow_unsafe_werkzeug=True)
