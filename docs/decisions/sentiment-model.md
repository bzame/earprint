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

**2026-12-13: i, `cardiffnlp/twitter-xlm-roberta-base-sentiment` run locally** (Bruno's call, on Claude's recommendation).

- Polarity = P(positive) − P(negative), label = the most likely class. Songs longer than the model's limit are split by stanza; the stanza scores are averaged, weighted by length.
- Reproducibility: pin the model revision and the package versions; record `model` and `scored_on` per song in the song database (`docs/strategy.md`, B.4).
- torch and transformers go in an optional extra (`pip install -e .[lyrics]`), so the rest of the project doesn't need them.
- Before use: re-read the model card and its licence.

Alternatives kept: ii (a local LLM through Ollama) as a later add-on for emotions and themes, once it is installed and tested; iii (hosted API) if figurative language proves too hard for i; iv (lexicon) not planned.

## Reopened, 2026-12-19: emotions, not only polarity

Bruno: three-way polarity (negative / neutral / positive) is review-style sentiment and too narrow for lyrics; the backlog wants each artist's recurring emotions (`strategy.md`, backlog 9). The 2026-12-13 options compared polarity models only; emotion classifiers weren't considered. Candidates found on 2026-12-19 (model cards read that day; none is trained on lyrics, and no ready lyrics model was found):

| ID | Model | Labels | Italian | Training data | Licence | Notes |
|---|---|---|---|---|---|---|
| v | `Horizon-Labs/multilingual-emotions-base` | 28 GoEmotions, multi-label; a mapping to Ekman's 6 ships with it | yes, listed | GoEmotions (English Reddit, human-labelled) machine-translated into 35 languages | Apache-2.0 | base mmBERT, 308M; 256 tokens; card: GoEmotions macro-F1 0.52 (tuned thresholds), BRIGHTER 6-emotion 0.42 |
| vi | `tabularisai/multilingual-emotion-classification` | 11 (anger, contempt, disgust, fear, frustration, gratitude, joy, love, neutral, sadness, surprise), multi-label | yes, listed | synthetic, LLM-generated; social media / reviews | MIT on its page, CC-BY-NC-4.0 per a third party: to check | base XLM-R (same family as i); 192 tokens; own test micro-F1 0.84, BRIGHTER 6-emotion 0.40 (third party) |
| vii | `MilaNLProc/xlm-emo-t` | 4 (anger, fear, joy, sadness) | not listed per language (19 languages) | real, human-labelled tweets | no explicit licence | too few labels for the backlog's use |
| viii | Zero-shot with `MoritzLaurer/mDeBERTa-v3-base-xnli-multilingual-nli-2mil7` | any set we write (emotions, and themes such as love, loss, rebellion) | yes, listed | NLI, machine-translated | MIT | one pass per label per chunk, so hours more on a CPU; scores less calibrated |

Plus ii (local LLM) above, still the richest and still untested.

Common caveats: benchmark figures come from different test sets and aren't comparable; all are trained on short social-media text, so a lyrics check by hand is the only real test. Untested here: mmBERT (v) under the pinned transformers and Smart App Control.
