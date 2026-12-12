---
name: research
description: Turns on the academic-research-skills toolkit only when a task needs it. Use for research questions, literature reviews, finding or comparing studies, fact-checking claims against sources, planning or writing a paper or essay with citations, checking references, or simulated peer review. Not for casual questions that need no sources.
---

# Research on demand

The academic-research-skills (ARS) plugin is switched off by default so it adds nothing to sessions that don't need it. This skill loads its instructions only for the task at hand.

## 1. Pick the size of the job

- **Quick factual question with a source or two** (e.g. "what does the research say about X?"): answer directly with web search and fetched sources. Don't load ARS; it's too heavy for this.
- **Real research or writing task**: continue below.

## 2. Find the ARS files

Use the first folder that exists:

1. `~/.claude/plugins/marketplaces/academic-research-skills`
2. `~/.cache/academic-research-skills`

If neither exists, download it once:

```bash
git clone -q --depth 1 https://github.com/Imbad0202/academic-research-skills ~/.cache/academic-research-skills
```

## 3. Load only the part that fits

Read that one `SKILL.md` and follow it. Read the other files it points to only when a step needs them, relative to that skill's folder.

| The person wants | Read |
| --- | --- |
| Research a topic, literature review, fact-check, systematic review | `deep-research/SKILL.md` |
| Plan, outline, write or revise a paper; abstract; check citations; AI-use disclosure | `academic-paper/SKILL.md` |
| Feedback on a draft as a reviewer would give it | `academic-paper-reviewer/SKILL.md` |
| The whole path from research question to finished paper | `academic-pipeline/SKILL.md` |
| Screen a list of studies against inclusion criteria | `sr-screener/SKILL.md` |

## 4. Differences from the full plugin

- The `/ars-…` slash commands and the plugin's agents aren't registered. Run each role's steps yourself, in this session, as ARS's inline mode describes.
- ARS's file-write guard isn't running, so take care to write only where the person expects.

## 5. Always

- Tell the person in one line that research mode is on and which part you loaded.
- Prefer modes that keep the person deciding (ARS's planning and guided modes) over writing everything for them, and remind them to check their course's AI policy before using it on graded work.
- For long sources, the `ask-gemini` skill can digest them first, if a Gemini key is set up.
