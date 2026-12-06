# Sessions: which plays make a session

Context (2026-12-06): step 3, analysis D3 (`docs/strategy.md`). A session is a run of plays split where the gap between the end of one play and the start of the next exceeds **30 minutes** (the threshold proposed in C.2; on the real export the picture barely changes at 15 or 60 minutes). Sessions are also the unit for clustering C.2 later.

The problem: the published outputs keep music and podcasts apart, with no "overall" level (Bruno's call, step 2). Sessions don't respect that line: on the real export, about a quarter of the sessions mix music and podcasts, and they hold over a third of the listening hours. Mixed sessions are also the longest ones (median about twice a pure music session).

## Options

### i. One session table over all listening, each session labelled music / podcast / mixed

- A new file `sessions.json` beside `music.json` and `podcasts.json`; every figure split by the label (music, podcast, mixed), so music and podcast are still never summed into one number without the split being visible.
- Pros: sessions as they happened; the mix is itself a finding (e.g. commute = podcast then music); the same table feeds C.2 clustering.
- Cons: a third "level" next to the two existing ones; the rule "no overall" needs a one-line exception (sessions are about time, not content).

### ii. Sessions per level, each built from that level's plays only

- Music sessions split by gaps between music plays, ignoring podcasts; podcast sessions likewise. Added to `music.json` and `podcasts.json`.
- Pros: keeps the two-level rule with no exception; no new file.
- Cons: distorts what happened: a music → podcast → music stretch becomes two music sessions (if the podcast lasts > 30 min) or one music session with a long hole counted as listening span. Lengths and start / end reasons stop describing real sittings.

### iii. As i, but publish only pure music and pure podcast sessions

- Pros: two clean levels, real sittings.
- Cons: drops over a third of the hours and exactly the longest sessions; the result is biased towards short sittings.

## Choice

**2026-12-06: i, one session table labelled music / podcast / mixed** (Bruno's call: "I often like to put podcasts between music"). Sessions are about time, not content: the one exception to the "no overall level" rule, and every figure stays split by the label.

Rule added with the choice (Bruno): a common way to start is to play a playlist and queue a podcast, so one song plays, then the podcast, then the playlist fills the remaining time. The real start is the podcast. A session counts as **started by a queued podcast** when its first play is a single song and the second is a podcast whose `reason_start` is `trackdone` or `fwdbtn` (it came from the queue, not from a tap); its start reason is published as `queued` and its lead kind as podcast. A podcast tapped while the first song plays (`clickrow`) is not counted: intent can't be told apart from a change of mind.

Alternatives kept: ii (sessions per level, if a level ever needs its own sittings, e.g. podcast-only listening habits) and iii (pure sessions only).
