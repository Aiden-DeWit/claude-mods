#!/usr/bin/env python3
"""Send a prompt, plus optional files (text, PDF, images), to Google's Gemini.

Uses Gemini's OpenAI-compatible endpoint, which takes the API key as a Bearer
token. The key is never stored here: this session's network proxy adds it to
every request to generativelanguage.googleapis.com, replacing the placeholder.
PDFs are turned into text locally (pdftotext) before sending.

Usage:
  gemini.py [--pro] [--model NAME] "prompt" [file ...]
  gemini.py --chat NAME "message" [file ...]   continue a saved conversation
  gemini.py --chat NAME --show                 print that conversation
  gemini.py --chat NAME --reset                start it over
  gemini.py --models          list the models the key can use
  gemini.py --usage           today's requests and tokens per model
"""
import argparse
import datetime
import time
import base64
import json
import mimetypes
import os
import shutil
import ssl
import subprocess
import sys
import urllib.error
import urllib.request

HOST = "https://generativelanguage.googleapis.com/v1beta/openai"
# On your own computer set GEMINI_API_KEY. In Claude cloud sessions the network
# proxy replaces this header with the key saved in the environment settings.
API_KEY = os.environ.get("GEMINI_API_KEY") or "proxy-injects-the-real-key"
USAGE_LOG = os.path.expanduser("~/.cache/gemini-usage.jsonl")
# Lighter model to fall back to when a model is out of quota.
FALLBACK = {"gemini-pro-latest": "gemini-flash-latest", "gemini-flash-latest": "gemini-flash-lite-latest"}
CA = "/root/.ccr/ca-bundle.crt"
CHAT_DIR = os.path.expanduser("~/.cache/gemini-chats")
IMAGE_TYPES = {".png", ".jpg", ".jpeg", ".webp", ".gif"}


def context():
    return ssl.create_default_context(cafile=CA) if os.path.exists(CA) else ssl.create_default_context()


class QuotaError(Exception):
    pass


def call(method, path, body=None):
    req = urllib.request.Request(
        f"{HOST}/{path}",
        method=method,
        data=None if body is None else json.dumps(body).encode(),
        headers={"Authorization": f"Bearer {API_KEY}", "Content-Type": "application/json"},
    )
    try:
        with urllib.request.urlopen(req, context=context(), timeout=600) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        detail = e.read().decode(errors="replace")[:800]
        if e.code == 429:
            raise QuotaError(detail)
        sys.exit(f"Gemini API error {e.code}: {detail}")


def log_usage(model, usage):
    os.makedirs(os.path.dirname(USAGE_LOG), exist_ok=True)
    with open(USAGE_LOG, "a") as f:
        f.write(json.dumps({"t": datetime.datetime.now().isoformat(timespec="seconds"), "model": model,
                            "in": usage.get("prompt_tokens", 0), "out": usage.get("completion_tokens", 0)}) + "\n")


def show_usage():
    today = datetime.date.today().isoformat()
    totals = {}
    if os.path.exists(USAGE_LOG):
        with open(USAGE_LOG) as f:
            for line in f:
                row = json.loads(line)
                if row["t"].startswith(today):
                    t = totals.setdefault(row["model"], [0, 0, 0])
                    t[0] += 1
                    t[1] += row["in"]
                    t[2] += row["out"]
    if not totals:
        print("No Gemini requests today.")
    for model, (n, tin, tout) in totals.items():
        print(f"{model}: {n} requests, {tin} tokens in, {tout} out (today)")


def complete(model, messages):
    """Send with retries on rate limits, then step down to a lighter model."""
    while True:
        for wait in (0, 20, 60):
            if wait:
                print(f"[gemini {model}: rate limited, waiting {wait}s]", file=sys.stderr)
                time.sleep(wait)
            try:
                return model, call("POST", "chat/completions", {"model": model, "messages": messages})
            except QuotaError as err:
                last = str(err)
                if "per day" in last.lower() or "PerDay" in last:
                    break  # a daily limit won't clear by waiting
        if model not in FALLBACK:
            sys.exit(f"Gemini quota reached for every model tried. Last error: {last[:400]}")
        print(f"[gemini {model}: out of quota, switching to {FALLBACK[model]}]", file=sys.stderr)
        model = FALLBACK[model]


def pdf_pages(path):
    """A PDF's text, one string per page: pdftotext if present, else the pypdf package."""
    if shutil.which("pdftotext"):
        text = subprocess.run(["pdftotext", "-layout", path, "-"], capture_output=True, text=True, check=True).stdout
        return text.split("\f")
    try:
        import pypdf
    except ImportError:
        sys.exit("Can't read PDFs yet. Run this once, then try again:  python -m pip install pypdf")
    return [page.extract_text() or "" for page in pypdf.PdfReader(path).pages]


def part_for(path):
    name = os.path.basename(path)
    ext = os.path.splitext(path)[1].lower()
    if ext in IMAGE_TYPES:
        mime = mimetypes.guess_type(path)[0] or "image/png"
        with open(path, "rb") as f:
            data = base64.b64encode(f.read()).decode()
        return {"type": "image_url", "image_url": {"url": f"data:{mime};base64,{data}"}}
    if ext == ".pdf":
        pages = pdf_pages(path)
        # Mark page breaks so answers can cite page numbers.
        text = "".join(f"\n[page {i + 1}]\n{pg}" for i, pg in enumerate(pages) if pg.strip())
    else:
        with open(path, encoding="utf-8", errors="replace") as f:
            text = f.read()
    return {"type": "text", "text": f"--- file: {name} ---\n{text}"}


def main():
    # Windows consoles default to a legacy code page; print answers as UTF-8.
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser()
    ap.add_argument("--pro", action="store_true", help="use the Pro model (slower, stronger)")
    ap.add_argument("--model", help="exact model name, e.g. gemini-flash-latest")
    ap.add_argument("--models", action="store_true", help="list available models and exit")
    ap.add_argument("--lite", action="store_true", help="use the lightest, cheapest model")
    ap.add_argument("--usage", action="store_true", help="show today's Gemini use and exit")
    ap.add_argument("--chat", help="name of a conversation to continue (kept between calls)")
    ap.add_argument("--system", help="standing instructions for a new conversation")
    ap.add_argument("--show", action="store_true", help="print the --chat conversation")
    ap.add_argument("--reset", action="store_true", help="delete the --chat conversation")
    ap.add_argument("prompt", nargs="?")
    ap.add_argument("files", nargs="*")
    a = ap.parse_args()

    if a.usage:
        show_usage()
        return
    if a.models:
        for m in call("GET", "models").get("data", []):
            print(m.get("id", "").removeprefix("models/"))
        return
    history_path = None
    history = []
    if a.chat:
        if not a.chat.replace("-", "").replace("_", "").isalnum():
            ap.error("--chat names use letters, digits, - and _ only")
        os.makedirs(CHAT_DIR, exist_ok=True)
        history_path = os.path.join(CHAT_DIR, f"{a.chat}.json")
        if a.reset:
            if os.path.exists(history_path):
                os.remove(history_path)
            print(f"Conversation '{a.chat}' cleared.")
            return
        if os.path.exists(history_path):
            with open(history_path) as f:
                history = json.load(f)
        if a.show:
            for m in history:
                text = m["content"] if isinstance(m["content"], str) else " ".join(
                    c.get("text", "[image]")[:2000] for c in m["content"])
                print(f"### {m['role']}\n{text}\n")
            return
    if not a.prompt:
        ap.error("a prompt is required")
    if a.system and not history:
        history.append({"role": "system", "content": a.system})

    model = a.model or ("gemini-pro-latest" if a.pro else "gemini-flash-lite-latest" if a.lite else "gemini-flash-latest")
    content = [part_for(p) for p in a.files] + [{"type": "text", "text": a.prompt}]
    messages = history + [{"role": "user", "content": content}]
    model, out = complete(model, messages)
    choices = out.get("choices") or []
    if not choices:
        sys.exit(f"No answer from Gemini: {json.dumps(out)[:800]}")
    answer = choices[0].get("message", {}).get("content", "")
    print(answer)
    if history_path:
        messages.append({"role": "assistant", "content": answer})
        with open(history_path, "w") as f:
            json.dump(messages, f)
    usage = out.get("usage", {})
    log_usage(model, usage)
    print(f"\n[gemini {model}: {usage.get('prompt_tokens', '?')} tokens in, {usage.get('completion_tokens', '?')} out]", file=sys.stderr)


if __name__ == "__main__":
    main()
