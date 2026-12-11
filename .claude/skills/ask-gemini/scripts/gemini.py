#!/usr/bin/env python3
"""Send a prompt, plus optional files (text, PDF, images), to Google's Gemini.

Uses Gemini's OpenAI-compatible endpoint, which takes the API key as a Bearer
token. The key is never stored here: this session's network proxy adds it to
every request to generativelanguage.googleapis.com, replacing the placeholder.
PDFs are turned into text locally (pdftotext) before sending.

Usage:
  gemini.py [--pro] [--model NAME] "prompt" [file ...]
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
    ap.add_argument("prompt", nargs="?")
    ap.add_argument("files", nargs="*")
    a = ap.parse_args()

    if a.models:
        for m in call("GET", "models").get("data", []):
            print(m.get("id", "").removeprefix("models/"))
        return
    if not a.prompt:
        ap.error("a prompt is required")

    model = a.model or ("gemini-pro-latest" if a.pro else "gemini-flash-latest")
    content = [part_for(p) for p in a.files] + [{"type": "text", "text": a.prompt}]
    out = call("POST", "chat/completions", {"model": model, "messages": [{"role": "user", "content": content}]})
    choices = out.get("choices") or []
    if not choices:
        sys.exit(f"No answer from Gemini: {json.dumps(out)[:800]}")
    print(choices[0].get("message", {}).get("content", ""))
    usage = out.get("usage", {})
    print(f"\n[gemini {model}: {usage.get('prompt_tokens', '?')} tokens in, {usage.get('completion_tokens', '?')} out]", file=sys.stderr)


if __name__ == "__main__":
    main()
