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
"""
import argparse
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
PLACEHOLDER_KEY = "proxy-injects-the-real-key"
CA = "/root/.ccr/ca-bundle.crt"
CHAT_DIR = os.path.expanduser("~/.cache/gemini-chats")
IMAGE_TYPES = {".png", ".jpg", ".jpeg", ".webp", ".gif"}


def context():
    return ssl.create_default_context(cafile=CA) if os.path.exists(CA) else ssl.create_default_context()


def call(method, path, body=None):
    req = urllib.request.Request(
        f"{HOST}/{path}",
        method=method,
        data=None if body is None else json.dumps(body).encode(),
        headers={"Authorization": f"Bearer {PLACEHOLDER_KEY}", "Content-Type": "application/json"},
    )
    try:
        with urllib.request.urlopen(req, context=context(), timeout=600) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        sys.exit(f"Gemini API error {e.code}: {e.read().decode(errors='replace')[:800]}")


def part_for(path):
    name = os.path.basename(path)
    ext = os.path.splitext(path)[1].lower()
    if ext in IMAGE_TYPES:
        mime = mimetypes.guess_type(path)[0] or "image/png"
        with open(path, "rb") as f:
            data = base64.b64encode(f.read()).decode()
        return {"type": "image_url", "image_url": {"url": f"data:{mime};base64,{data}"}}
    if ext == ".pdf":
        if not shutil.which("pdftotext"):
            sys.exit("pdftotext is not installed, so PDFs can't be read; install poppler-utils.")
        text = subprocess.run(["pdftotext", "-layout", path, "-"], capture_output=True, text=True, check=True).stdout
        # Mark page breaks so answers can cite page numbers.
        pages = text.split("\f")
        text = "".join(f"\n[page {i + 1}]\n{pg}" for i, pg in enumerate(pages) if pg.strip())
    else:
        with open(path, encoding="utf-8", errors="replace") as f:
            text = f.read()
    return {"type": "text", "text": f"--- file: {name} ---\n{text}"}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--pro", action="store_true", help="use the Pro model (slower, stronger)")
    ap.add_argument("--model", help="exact model name, e.g. gemini-flash-latest")
    ap.add_argument("--models", action="store_true", help="list available models and exit")
    ap.add_argument("--chat", help="name of a conversation to continue (kept between calls)")
    ap.add_argument("--system", help="standing instructions for a new conversation")
    ap.add_argument("--show", action="store_true", help="print the --chat conversation")
    ap.add_argument("--reset", action="store_true", help="delete the --chat conversation")
    ap.add_argument("prompt", nargs="?")
    ap.add_argument("files", nargs="*")
    a = ap.parse_args()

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

    model = a.model or ("gemini-pro-latest" if a.pro else "gemini-flash-latest")
    content = [part_for(p) for p in a.files] + [{"type": "text", "text": a.prompt}]
    messages = history + [{"role": "user", "content": content}]
    out = call("POST", "chat/completions", {"model": model, "messages": messages})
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
    print(f"\n[gemini {model}: {usage.get('prompt_tokens', '?')} tokens in, {usage.get('completion_tokens', '?')} out]", file=sys.stderr)


if __name__ == "__main__":
    main()
