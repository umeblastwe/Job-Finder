"""Web version (Render). Local test: python app.py -> http://localhost:5000"""
import time
from flask import Flask
import job_finder

app = Flask(__name__)
CACHE = {"time": 0, "jobs": []}
SIX_HOURS = 6 * 60 * 60  # job sites par bar bar request na jaye

@app.route("/")
def home():
    if not CACHE["jobs"] or time.time() - CACHE["time"] > SIX_HOURS:
        CACHE["jobs"] = job_finder.collect()
        CACHE["time"] = time.time()
    return job_finder.page(CACHE["jobs"])

if __name__ == "__main__":
    app.run()
