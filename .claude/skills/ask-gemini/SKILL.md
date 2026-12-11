---
name: ask-gemini
description: Hand bulky reading to Google's Gemini to save Claude tokens. Use when a task means reading a lot of raw material whose details Claude does not need word for word, such as summarizing a long PDF or webpage, skimming many papers to find the relevant ones, pulling facts or tables out of big files, or transcribing images. Also use when the person says "use Gemini" or "ask Gemini". Not for final answers, judgment calls, code changes or anything private.
---

# Ask Gemini

Gemini reads the bulky material and hands back a short digest; Claude then works from the digest. This saves Claude's context and usage on big inputs.

## When to use it

- A PDF, webpage or file is long (roughly 30+ pages or 20,000+ words) and only parts of it matter.
- Many sources need a first skim to decide which ones to read properly.
- Extracting specific facts, quotes, numbers or tables from large files.
- The person asks for Gemini.

## When not to use it

- Short material: reading it directly costs less than explaining it to Gemini.
- Anything private or sensitive (grades, health, personal documents, school accounts): it would be sent to Google.
- The final answer, claims the person will rely on, or exact quotes for citation: verify these against the source yourself.

## How

```bash
python3 .claude/skills/ask-gemini/scripts/gemini.py "Summarize the methods and main findings. Quote the key sentences exactly, with page numbers." paper.pdf
```

- `--pro` uses the stronger Pro model for harder reading; the default Flash model is faster and cheaper.
- Pass several files at once; text, PDF and image files all work. PDFs are turned into text with page markers first, so ask for page numbers; figures inside PDFs are not sent.
- To read a webpage, download it first (`curl -sL URL -o page.html`), then pass the file.
- `--models` lists which models the key can use, if a model name stops working.

## Rules

- Ask Gemini for **exact quotes with locations**, not paraphrase, so claims can be checked.
- Tell the person when an answer relied on Gemini's digest rather than Claude reading the source in full.
- If the key is missing or rejected (error 400/401/403), say so; don't pretend Gemini answered.
