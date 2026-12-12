---
name: ask-gemini
description: Hand bulky reading and side jobs to Google's Gemini to save Claude tokens, including in the background while Claude keeps working. Use when a task means reading a lot of raw material whose details Claude does not need word for word (summarizing a long PDF or webpage, skimming many papers, pulling facts or tables out of big files, transcribing images), for multi-step jobs Claude can delegate and check, or when the person says "use Gemini" or "ask Gemini". Not for final answers, judgment calls, code changes or anything private.
---

# Ask Gemini

Claude is in charge: Gemini does bulky reading or a bounded side job, Claude checks the result and gives the person the answer. The script is `scripts/gemini.py` in this skill's folder; below, `G` stands for its full path.

## Pick the model

Use the cheapest model that can do the job. The `-latest` names always point at Google's current version, so they keep working as models change.

| Job | Flag | Model |
| --- | --- | --- |
| Simple extraction: find dates, names, numbers, a table; sort or label a list; transcribe an image | `--lite` | gemini-flash-lite-latest |
| Default: summarize a PDF or page, skim papers for relevance, compare a few sources | (none) | gemini-flash-latest |
| Hard reading: dense methods or maths, weighing conflicting studies, careful critique | `--pro` | gemini-pro-latest |

Start one level lower when unsure and step up only if the answer is thin or wrong. Pro has much smaller free limits, so keep it for the few jobs that need it.

## Stay inside the limits

- Before a big batch (more than about 10 requests), run `python3 $G --usage` to see today's requests and tokens per model.
- The script handles limits itself: on a rate limit it waits (20 s, then 60 s) and retries; on a daily limit it steps down (Pro to Flash to Flash-Lite) and says so.
- Batch work: send several files in one request rather than one request each, and don't send material Claude has already read.
- If every model is out of quota, say so plainly and do the job directly instead.

## Run it in the background

For long jobs, start the command with the Bash tool's background option and carry on with other work; you're told when it finishes. Save output to a file (`> gemini-out.md`) when it will be long.

## How

```bash
python3 $G "Summarize the methods and main findings. Quote the key sentences exactly, with page numbers." paper.pdf
python3 $G --lite "List every date and dollar amount in these files as a table." a.pdf b.pdf
python3 $G --pro "Where do these two studies disagree, and which design is stronger? Quote both." x.pdf y.pdf
```

- Text, PDF and image files all work. PDFs become text with page markers, so ask for page numbers; figures inside PDFs are not sent.
- On Windows the command is `python`, not `python3`. If PDFs fail there, the script says to run `python -m pip install pypdf` once.
- For a webpage, download it first (`curl -sL URL -o page.html`) and pass the file.
- `--models` lists the models the key can use.

## A conversation with Gemini

For several back-and-forth steps, keep a named conversation so Gemini remembers earlier turns:

```bash
python3 $G --chat lit-scan --system "You are a research assistant. Quote sources exactly, with page numbers." "List each paper's main finding." a.pdf b.pdf
python3 $G --chat lit-scan "Paper b's finding is misstated: re-read page 4 and correct it."
python3 $G --chat lit-scan --show     # the whole exchange
python3 $G --chat lit-scan --reset    # start over
```

Each turn resends the whole conversation, so reset or use a new name when the topic changes.

## Rules

- Ask Gemini for **exact quotes with locations**, not paraphrase, and spot-check them against the source.
- Tell the person when an answer relied on Gemini's digest rather than Claude reading the source in full.
- Never send private or sensitive material (grades, health, personal documents, school accounts): it goes to Google.
- If the key is missing or rejected (error 400, 401 or 403), say so; never pretend Gemini answered. On a personal computer the key comes from the `GEMINI_API_KEY` environment variable; in Claude cloud sessions it is injected from the environment's settings.
