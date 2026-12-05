"""
One-Page Market Brief with Proof - web app backend (free Groq API version).
Pipeline: extract facts (verbatim quotes) -> draft brief -> verify every figure in plain Python.
"""
import json
import os
import re
import time

import requests
from dotenv import load_dotenv
from flask import Flask, jsonify, render_template, request

load_dotenv()

API_URL = "https://api.groq.com/openai/v1/chat/completions"
MODEL = os.getenv("MODEL", "llama-3.3-70b-versatile")
MAX_SOURCES = 8
MAX_CHARS_PER_SOURCE = 8000  # keeps requests inside the free-tier token limits

app = Flask(__name__)


def get_key():
    key = os.getenv("GROQ_API_KEY")
    if not key:
        raise RuntimeError("GROQ_API_KEY is not set. Add it to your .env file.")
    return key


def ask_json(key, system, user, max_tokens=3000):
    payload = {
        "model": MODEL,
        "messages": [
            {"role": "system", "content": system + "\nReturn ONLY a valid JSON object. No markdown, no commentary."},
            {"role": "user", "content": user},
        ],
        "temperature": 0.2,
        "max_tokens": max_tokens,
        "response_format": {"type": "json_object"},
    }
    for _ in range(4):
        r = requests.post(API_URL, headers={"Authorization": f"Bearer {key}"}, json=payload, timeout=90)
        if r.status_code == 429:  # free-tier rate limit: wait and retry
            try:
                wait = float(r.headers.get("retry-after", 20))
            except ValueError:
                wait = 20
            time.sleep(min(wait + 1, 60))
            continue
        if r.status_code != 200:
            raise RuntimeError(f"API error {r.status_code}: {r.text[:200]}")
        try:
            return json.loads(r.json()["choices"][0]["message"]["content"])
        except (json.JSONDecodeError, KeyError, IndexError):
            raise ValueError("The model returned malformed JSON. Please try again.")
    raise RuntimeError("Free-tier rate limit reached. Wait a minute and try again, or use fewer/shorter sources.")


def norm(s):
    return re.sub(r"\s+", " ", s.lower()).strip()


NUM_RE = re.compile(r"\d[\d,]*\.?\d*")


def numbers_in(text):
    out = []
    for m in NUM_RE.findall(text):
        m = m.replace(",", "").rstrip(".")
        if m:
            out.append(m)
    return out


def extract_facts(key, topic, sources):
    facts, n = [], 1
    for sid, src in sources.items():
        result = ask_json(
            key,
            "You extract numeric facts from a source text. Use ONLY the text given.",
            f"Topic: {topic}\n\nExtract up to 8 numeric facts relevant to the topic from the text below. "
            'Return a JSON object {"facts": [...]}. Each fact: {"claim": short description, '
            '"figure": the number exactly as written in the text, "year": year the figure refers to or null, '
            '"quote": the full sentence copied VERBATIM from the text containing that figure}.\n\nTEXT:\n'
            + src["text"],
        )
        items = result.get("facts", []) if isinstance(result, dict) else []
        for it in items:
            if not isinstance(it, dict) or not all(k in it for k in ("claim", "figure", "quote")):
                continue
            facts.append({
                "id": f"F{n}",
                "source_id": sid,
                "claim": str(it["claim"]),
                "figure": str(it["figure"]),
                "year": it.get("year"),
                "quote": str(it["quote"]),
            })
            n += 1
    return facts


def draft_brief(key, topic, facts):
    slim = [{k: f[k] for k in ("id", "claim", "figure", "year")} for f in facts]
    result = ask_json(
        key,
        "You write concise market briefs. Use ONLY the facts provided. Never add a number that is not in the facts.",
        f"Write a one-page brief (about 250 words) on: {topic}.\n"
        'Return a JSON object {"sentences": [{"text": sentence, "fact_ids": ["F1", ...]}]}. '
        "Every sentence containing a number must list the fact ids it relies on.\n\nFACTS:\n"
        + json.dumps(slim, indent=2),
    )
    draft = result.get("sentences") if isinstance(result, dict) else None
    if not isinstance(draft, list):
        raise ValueError("Draft was not a list of sentences. Please try again.")
    return draft


def verify(sources, facts, draft):
    by_id = {f["id"]: f for f in facts}
    for f in facts:
        src_text = norm(sources[f["source_id"]]["text"])
        f["quote_in_source"] = norm(f["quote"]) in src_text
        f["figure_in_quote"] = f["figure"].replace(",", "") in f["quote"].replace(",", "")
        f["fact_ok"] = f["quote_in_source"] and f["figure_in_quote"]

    rows, sentences = [], []
    for s in draft:
        text = str(s.get("text", ""))
        cited = [by_id[i] for i in s.get("fact_ids", []) if i in by_id]
        flagged = False
        for num in numbers_in(text):
            match = [f for f in cited if num in f["quote"].replace(",", "")]
            if not cited:
                status = "NO_SOURCE_CITED"
            elif not match:
                status = "NUMBER_MISMATCH"
            elif not any(f["fact_ok"] for f in match):
                status = "QUOTE_NOT_IN_SOURCE"
            else:
                status = "VERIFIED"
            f0 = match[0] if match else (cited[0] if cited else None)
            if status != "VERIFIED":
                flagged = True
            rows.append({
                "number": num,
                "sentence": text,
                "fact_ids": ",".join(s.get("fact_ids", [])),
                "quote": f0["quote"] if f0 else "",
                "source_url": sources[f0["source_id"]]["url"] if f0 else "",
                "status": status,
            })
        sentences.append({"text": text, "fact_ids": s.get("fact_ids", []), "flagged": flagged})
    return rows, sentences


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/api/generate", methods=["POST"])
def generate():
    data = request.get_json(silent=True) or {}
    topic = str(data.get("topic", "")).strip()
    raw = data.get("sources", [])
    if not topic:
        return jsonify(error="Please enter a topic."), 400

    sources = {}
    for item in raw[:MAX_SOURCES]:
        text = str(item.get("text", "")).strip()[:MAX_CHARS_PER_SOURCE]
        if len(text) < 100:
            continue
        sources[f"S{len(sources) + 1}"] = {"url": str(item.get("url", "")).strip() or "(no url)", "text": text}
    if len(sources) < 2:
        return jsonify(error="Add at least 2 sources with some text (100+ characters each)."), 400

    try:
        key = get_key()
        facts = extract_facts(key, topic, sources)
        if not facts:
            return jsonify(error="No numeric facts could be extracted from these sources."), 422
        draft = draft_brief(key, topic, facts)
        rows, sentences = verify(sources, facts, draft)
    except (RuntimeError, ValueError) as e:
        return jsonify(error=str(e)), 500
    except requests.RequestException as e:
        return jsonify(error=f"Network error calling the API: {e}"), 502

    return jsonify(
        topic=topic,
        sentences=sentences,
        rows=rows,
        sources=[{"id": k, "url": v["url"]} for k, v in sources.items()],
    )


if __name__ == "__main__":
    app.run(debug=True, port=5000)
