"""Compare two emotion models on a hand-picked list of songs (docs/decisions/sentiment-model.md).

Reads `<data>/emotion-test/songs.txt` (one `artist | title` per line), fetches each
song's lyrics from LRCLIB, scores them with both models and writes
`<data>/emotion-test/results.md`. Lyrics stay in memory: never written, never printed.

    python -I -X utf8 scripts/emotion_test.py
"""

import json
import re
import time
import unicodedata
import urllib.parse
import urllib.request

import torch
from huggingface_hub import hf_hub_download
from transformers import AutoModelForSequenceClassification, AutoTokenizer

from earprint import paths

MODELS = {
    "horizon": ("Horizon-Labs/multilingual-emotions-base", 256),
    "tabularisai": ("tabularisai/multilingual-emotion-classification", 192),
}
USER_AGENT = "earprint/0.1 (https://github.com/bzame/earprint)"
TOP = 4


def norm(s: str) -> str:
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", " ", s).strip()


def clean_title(title: str) -> str:
    title = re.split(r" - ", title)[0]  # "Song - Remastered 2011", "Song - Live"
    return re.sub(r"\s*[(\[][^)\]]*(feat|remaster|version|live|edit)[^)\]]*[)\]]", "", title, flags=re.I).strip()


def lrclib(artist: str, title: str) -> tuple[str, str | None]:
    """Return (status, lyrics); lyrics only when status is 'found'."""
    q = urllib.parse.urlencode({"track_name": clean_title(title), "artist_name": artist})
    req = urllib.request.Request(f"https://lrclib.net/api/search?{q}", headers={"User-Agent": USER_AGENT})
    while True:
        try:
            with urllib.request.urlopen(req, timeout=30) as r:
                results = json.load(r)
            break
        except urllib.error.HTTPError as e:
            if e.code != 429:
                return f"error {e.code}", None
            time.sleep(int(e.headers.get("Retry-After", "10")))
    for res in results:
        if norm(res.get("artistName") or "") != norm(artist):
            continue
        if res.get("instrumental"):
            return "instrumental", None
        if res.get("plainLyrics"):
            return "found", res["plainLyrics"]
    return "not_found", None


def stanzas(lyrics: str) -> list[str]:
    text = re.sub(r"^\s*\[[^\]]*\]\s*$", "", lyrics, flags=re.M)  # [Chorus], [Verse 1]
    return [s.strip() for s in re.split(r"\n\s*\n", text) if s.strip()]


class Scorer:
    def __init__(self, name: str, max_tokens: int):
        self.tok = AutoTokenizer.from_pretrained(name)
        self.model = AutoModelForSequenceClassification.from_pretrained(name).eval()
        self.labels = self.model.config.id2label
        self.max = max_tokens

    def chunks(self, parts: list[str]) -> list[str]:
        out, cur = [], ""
        for p in parts:
            cand = f"{cur}\n\n{p}" if cur else p
            if cur and len(self.tok(cand)["input_ids"]) > self.max:
                out.append(cur)
                cand = p
            cur = cand
        return out + ([cur] if cur else [])

    def score(self, lyrics: str) -> dict[str, float]:
        """Per-label probability, averaged over chunks weighted by token count."""
        total, weight = None, 0
        for c in self.chunks(stanzas(lyrics)):
            enc = self.tok(c, return_tensors="pt", truncation=True, max_length=self.max)
            n = enc["input_ids"].shape[1]
            with torch.no_grad():
                p = torch.sigmoid(self.model(**enc).logits[0])
            total = p * n if total is None else total + p * n
            weight += n
        return {self.labels[i]: float(v) for i, v in enumerate(total / weight)}


def top(probs: dict[str, float], n: int = TOP) -> str:
    return ", ".join(f"{k} {v:.2f}" for k, v in sorted(probs.items(), key=lambda kv: -kv[1])[:n])


def ekman(probs: dict[str, float], mapping: dict[str, list[str]]) -> dict[str, float]:
    """Group GoEmotions labels into Ekman's emotions: max probability within each group."""
    return {group: max(probs.get(l, 0.0) for l in labels) for group, labels in mapping.items()}


def main() -> None:
    folder = paths.data_dir() / "emotion-test"
    songs = [tuple(x.strip() for x in line.split("|", 1))
             for line in (folder / "songs.txt").read_text(encoding="utf-8").splitlines()
             if line.strip() and not line.startswith("#") and "|" in line]
    out = folder / "results.md"
    verdicts = {}  # keep Bruno's verdicts across reruns, by artist and title
    if out.exists():
        for line in out.read_text(encoding="utf-8").splitlines():
            cells = [c.strip() for c in line.strip().strip("|").split("|")]
            if len(cells) == 7 and cells[0].isdigit():
                verdicts[(cells[1], cells[2])] = cells[6]
    scorers = {k: Scorer(*v) for k, v in MODELS.items()}
    mapping = json.loads(open(hf_hub_download(MODELS["horizon"][0], "ekman_mapping.json"), encoding="utf-8").read())

    rows = []
    for i, (artist, title) in enumerate(songs, 1):
        status, lyrics = lrclib(artist, title)
        print(f"{i}/{len(songs)} {status}")
        v = verdicts.get((artist, title), "")
        if lyrics:
            h, t = scorers["horizon"].score(lyrics), scorers["tabularisai"].score(lyrics)
            rows.append(f"| {i} | {artist} | {title} | {top(h)} | {top(ekman(h, mapping), 2)} | {top(t)} | {v} |")
        else:
            rows.append(f"| {i} | {artist} | {title} | ({status}) | | | {v} |")
        del lyrics
        time.sleep(0.5)

    head = ["# Emotion test results", "",
            "Scores are probabilities (0–1), averaged over the song; several emotions can be high at once.",
            "Last column: which model reads the song better (H, T, both, neither), and why if you like.", "",
            "| ID | Artist | Title | Horizon (28 emotions) | Horizon, Ekman groups | tabularisai (11 emotions) | Your verdict |",
            "|---|---|---|---|---|---|---|"]
    out.write_text("\n".join(head + rows) + "\n", encoding="utf-8")
    print("written", out)


if __name__ == "__main__":
    main()
