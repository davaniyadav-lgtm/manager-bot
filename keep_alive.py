from flask import Flask
from threading import Thread

app = Flask(__name__)

@app.route("/")
def home():
    return "ZORO MANAGER is alive! 🗡️"

@app.route("/ping")
def ping():
    return "pong"

def run():
    app.run(host="0.0.0.0", port=8080, debug=False, use_reloader=False)

def keep_alive():
    t = Thread(target=run, daemon=True)
    t.start()
