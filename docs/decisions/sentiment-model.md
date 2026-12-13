# Sentiment model

Context (2026-12-13): step 4, analysis B (`docs/strategy.md`). Each song's lyrics get a polarity (−1…1) and a label. The model must handle English and Italian (about one song in eight with lyrics is Italian, per the check in `lyrics-source.md`), run on Windows under Smart App Control (`tooling.md`), and should give the same score on every run so the published figures can be reproduced.

Feasibility check, 2026-12-13 (BRUNO, Python 3.14, CPU): torch 2.15.0+cpu and transformers 5.27.1 install and load under Smart App Control, with numpy 2.5.5, tokenizers 0.23.3, safetensors 0.8.0 and sentencepiece 0.2.3 (details in `tooling.md`). Option i scored test sentences written for the check (not lyrics) as expected in both languages, including a neutral one.

## Options

### i. A multilingual sentiment classifier, run locally: `cardiffnlp/twitter-xlm-roberta-base-sentiment`

- An XLM-RoBERTa model fine-tuned for sentiment on tweets in several languages, Italian among them (per its model card; re-check the card and its licence before use). Gives probabilities for negative / neutral / positive; polarity = P(positive) − P(negative).
- Pros: tested and working here; deterministic; lyrics never leave the machine; fast enough for ~7,000 songs on a CPU.
- Cons: trained on tweets, not lyrics, so irony and metaphor will be misread at times (the page must say so); reads at most 512 tokens, so long songs are scored by stanza and averaged; adds torch (a large download) as an optional dependency.

### ii. A local general-purpose LLM through Ollama (e.g. the Qwen or Gemma families)

- Pros: richer output on request (emotions, themes, irony), multilingual; lyrics stay local.
- Cons: Ollama isn't installed on BRUNO and is untested under Smart App Control; slow on a CPU for ~7,000 songs; scores vary between runs and model versions unless pinned and run at temperature 0; prompts become part of the method.

### iii. An LLM through a hosted API

- Pros: no local DLLs; the strongest reading of figurative language.
- Cons: sends every lyric to a third party; a cost per run; the provider's model changes over time, so reruns may differ.

### iv. A sentiment lexicon (e.g. VADER)

- Pros: tiny, pure Python, fully transparent.
- Cons: built for English; Italian lexicons are weak, and word counting misses negation and context in verse.

## Choice

_To be recorded in a separate commit._
