# toolkit

Two skills that Claude uses when a task calls for them. Neither adds anything to a session until it's needed.

## ask-gemini

Claude hands long reading (big PDFs, webpages, many papers) or bounded side jobs to Google's Gemini, checks what comes back, and answers you. This saves Claude tokens. Claude picks the cheapest Gemini model that fits the job, waits and retries on rate limits, and steps down to a lighter model when one runs out of daily quota.

It needs a Gemini API key from https://aistudio.google.com/apikey :

- **Claude cloud sessions:** save it in the environment's settings as a network secret for `generativelanguage.googleapis.com` (sent as `Authorization: Bearer`).
- **Your own computer:** set the environment variable `GEMINI_API_KEY` to the key.

Never put the key in a file in this repository or paste it into a chat.

## research

When you ask a research question or for help with a paper, Claude loads only the matching part of [academic-research-skills](https://github.com/Imbad0202/academic-research-skills), downloading it the first time. Quick questions get a direct, sourced answer instead.
