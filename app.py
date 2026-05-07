from __future__ import annotations

import json
import re
import uuid
from collections import Counter
from pathlib import Path

from flask import Flask, redirect, render_template, request, url_for

BASE_DIR = Path(__file__).resolve().parent
DATA_FILE = BASE_DIR / "data" / "feedback.json"

app = Flask(__name__)
app.config["SEND_FILE_MAX_AGE_DEFAULT"] = 0

POSITIVE = {"excellent", "good", "great", "love", "smooth", "helpful", "fast", "easy", "clean", "amazing", "friendly", "best"}
NEGATIVE = {"bad", "slow", "confusing", "poor", "hate", "bug", "broken", "hard", "delay", "issue", "worst", "missing"}
SEED = [
    {"id": "f1", "source": "App Review", "text": "The dashboard is clean and helpful but the export is slow.", "sentiment": "Mixed", "score": 63, "topics": ["dashboard", "export"]},
    {"id": "f2", "source": "Survey", "text": "Support was friendly and the new UI feels amazing.", "sentiment": "Positive", "score": 91, "topics": ["support", "ui"]},
    {"id": "f3", "source": "Email", "text": "Login has a delay and the chart labels are confusing.", "sentiment": "Negative", "score": 31, "topics": ["login", "chart"]},
]


@app.after_request
def no_cache(response):
    response.headers["Cache-Control"] = "no-store, no-cache, must-revalidate, max-age=0"
    return response


def load_feedback() -> list[dict]:
    if not DATA_FILE.exists():
        return SEED.copy()
    return json.loads(DATA_FILE.read_text(encoding="utf-8"))


def save_feedback(items: list[dict]) -> None:
    DATA_FILE.parent.mkdir(exist_ok=True)
    DATA_FILE.write_text(json.dumps(items, indent=2), encoding="utf-8")


def analyse(text: str, source: str) -> dict:
    words = re.findall(r"[a-zA-Z]+", text.lower())
    pos = sum(1 for word in words if word in POSITIVE)
    neg = sum(1 for word in words if word in NEGATIVE)
    score = max(5, min(98, 55 + (pos * 14) - (neg * 15)))
    sentiment = "Positive" if score >= 70 else "Negative" if score < 45 else "Mixed"
    ignore = POSITIVE | NEGATIVE | {"the", "and", "with", "was", "are", "this", "that", "for", "but", "has", "have", "its", "new"}
    topics = [word for word, _ in Counter(word for word in words if len(word) > 3 and word not in ignore).most_common(4)]
    return {"id": uuid.uuid4().hex, "source": source, "text": text, "sentiment": sentiment, "score": score, "topics": topics or ["general"]}


@app.route("/", methods=["GET", "POST"])
def index():
    items = load_feedback()
    if request.method == "POST":
        items.insert(0, analyse(request.form.get("text", ""), request.form.get("source", "Manual")))
        save_feedback(items)
        return redirect(url_for("index"))
    counts = Counter(item["sentiment"] for item in items)
    avg = round(sum(item["score"] for item in items) / max(1, len(items)))
    topics = Counter(topic for item in items for topic in item["topics"]).most_common(8)
    return render_template("index.html", items=items, counts=counts, avg=avg, topics=topics)


@app.route("/delete/<item_id>", methods=["POST"])
def delete(item_id: str):
    save_feedback([item for item in load_feedback() if item["id"] != item_id])
    return redirect(url_for("index"))


if __name__ == "__main__":
    app.run(debug=True, port=5192)
