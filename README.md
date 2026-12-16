# Soulprint

**Share the connection, not the data.**

Alex and Maya matched on 1soul three days ago. They haven't met. They both watched *How to make photographs with sunlight*, but neither needs access to the other's watch history to discover that. Soulprint finds the overlap, asks both people before revealing it, and gives their agents a concrete task: find a beginner cyanotype workshop in London they can both attend.

**Modal General Track · 1soul Agent Integration · Matchmaker Agent**

[Follow the film](#from-two-private-histories-to-a-replanned-meeting) · [Inspect the Modal run](#live-run) · [Run locally](#quickstart)

## From two private histories to a replanned meeting

The submitted film tells the story in five steps. The CLI follows the same people, shared interest and two workshop slots; the film's separate devices, 1soul entry point, booking confirmations and calendar updates are illustrative. Participants, listings, prices, schedules and bookings in the story are sample data.

### 1. Compare selected items, not entire histories

Alex and Maya select which items can be compared. The first result says **“Common ground found”**, not what the item is. One person pressing “Allow reveal” isn't enough. After both consent, only the shared video is named; Alex's other picks remain private from Maya and vice versa in the product design.

The CLI deduplicates approved IDs and computes `HMAC-SHA-256(session_key, canonical_id)` with a fresh 32-byte key. It compares the two token sets **inside one trusted process**, emits a count only after both comparison approvals, and resolves an intersecting ID to a label only if it is on the allowlist and both reveal approvals are present. The original IDs, key and token sets are not sent to Modal. This is a local HMAC comparison, **not** a secure two-device PSI implementation. The separate-device design is [below](#production-privacy-design).

### 2. Turn the revealed video into a planning task

The history-matching step is done. The new task is **“Find a beginner cyanotype experience in London on Saturday 19 December for two.”** The film visualises public listing discovery; the CLI uses a fictional catalog, not live search. Its deterministic policy filters on the approved hook and ranks by number of tag matches, then candidate ID; the optional Claude adapter selects IDs from that same prefiltered list, and the caller validates the response. Neither selector receives the two private profiles.

Alex's constraint is **finish by 16:00**. Maya's is **£20 per person**. The caller checks budget, full-slot availability and travel separately for each profile. This is why **Sun-print botanicals** at 16:30–18:00 fails for Alex but not Maya, and the **£45 cyanotype masterclass** fails for Maya but not Alex. A veto is a hard constraint, not a soft preference the other person's enthusiasm can outweigh.

### 3. Fan out candidate work on Modal

```mermaid
flowchart LR
    A["Alex's approved picks"] --> H["Local HMAC: count, then approved hook"]
    B["Maya's approved picks"] --> H
    H --> S["Caller shortlists catalog options"]
    S --> P["Caller derives per-candidate signals separately"]
    P -->|"score_candidate.starmap: 12 initial jobs"| M["Modal: score each side independently"]
    M -->|"candidate ID · feasible · U_A · U_B"| N["Caller selects a mutually feasible option"]
    N --> C{"Both accept this slot?"}
    C -->|Yes| D["Demo acceptance; no external write"]
    D -->|"Simulated host move: 6 replacement jobs"| S
```

The film depicts public-listing evaluation with `evaluate_experience.map()` and private accept/reject checks afterward. **This repo runs a different worker boundary:** [`soulprint/app.py`](soulprint/app.py) calls `score_candidate.starmap` with `(candidate_id, alex_signals, maya_signals)`. Each bundle contains three hard-check booleans (budget, availability, reachability), a format rating, and a short-trip flag. The exact budget, free windows and transit estimates stay on the caller, but **the derived signals can still leak information** across repeated candidates. A worker returns the candidate ID, mutual feasibility and two utilities. Twelve and six are **job** counts, not measured container counts or a performance claim.

A worker gives a vetoed side zero; otherwise it computes `1 + format_rating + int(short_trip)`. The caller discards infeasible options, then maximises the Nash product `U_A × U_B` (zero disagreement baseline, ties by candidate ID). The first winner is **Beginner cyanotype workshop, The Print Room, Peckham, Saturday 14:00–15:30, £16 each**. The utilities are fixture values about this plan, not predictions of interpersonal compatibility.

### 4. Treat a booking as an action, not a chat message

The film shows each person approving the **same proposal revision**, then a booking receipt and calendar updates. The CLI demonstrates two affirmative decisions and records a sample acceptance only. It does not authenticate the parties or write to a booking provider or calendar.

In a provider-backed flow, the coordinator canonicalises the candidate/slot, venue, time zone, price, currency and attendees, and binds both signed, expiring approvals to that revision digest. A scoped connector writes once using a revision-based idempotency key. It reads the provider record back and verifies the slot and party size before marking the booking confirmed or touching calendars. An approval of the first slot never authorises a different one.

### 5. A host move invalidates the original decision

The Print Room moves the 14:00 slot. The CLI excludes that slot, reads six options from the simulated updated feed, and scores them again on Modal. **11:30–13:00 at the same venue, £16 each** wins the second round and needs two fresh yeses. The film shows a rebooking and new calendar entries; the run below verifies replanning and renewed approval, not those external writes.

## Live run

This is the verbatim CLI trace from a completed Modal run with **fictional demo data** and scripted approvals.

```text
Soulprint | FICTIONAL DEMO DATA | Alex + Maya | Modal
[consent] scripted demo responses; use --interactive to decide
[consent] compare approved items: Alex=yes, Maya=yes
[overlap] 1 shared approved item; no item IDs disclosed
[consent] reveal approved hooks: Alex=yes, Maya=yes
[overlap] released hook: How to make photographs with sunlight
[agent] deterministic tag matching: anthotype-afternoon, botanical-printing, camera-obscura, cyanotype-fabric, cyanotype-masterclass, darkroom-intro, light-and-paper, lino-evening, photogram-workshop, pinhole-build, print-room-1400, sun-print-botanicals
[Modal] dispatch 12 score_candidate job(s), one per candidate
[Modal] anthotype-afternoon: feasible=False, U_A=0, U_B=4, product=0
[Modal] botanical-printing: feasible=False, U_A=0, U_B=0, product=0
[Modal] camera-obscura: feasible=False, U_A=5, U_B=0, product=0
[Modal] cyanotype-fabric: feasible=False, U_A=0, U_B=0, product=0
[Modal] cyanotype-masterclass: feasible=False, U_A=4, U_B=0, product=0
[Modal] darkroom-intro: feasible=False, U_A=4, U_B=0, product=0
[Modal] light-and-paper: feasible=False, U_A=5, U_B=0, product=0
[Modal] lino-evening: feasible=False, U_A=0, U_B=0, product=0
[Modal] photogram-workshop: feasible=False, U_A=5, U_B=0, product=0
[Modal] pinhole-build: feasible=False, U_A=0, U_B=0, product=0
[Modal] print-room-1400: feasible=True, U_A=7, U_B=6, product=42
[Modal] sun-print-botanicals: feasible=False, U_A=0, U_B=4, product=0
[agent] Nash winner: Beginner cyanotype workshop | The Print Room, Peckham, London, Saturday 14:00–15:30 | £16 each
[consent] plan print-room-1400: Alex=yes, Maya=yes
[plan] accepted in this demo: print-room-1400 (no reservation created)
[disruption] simulated host moved print-room-1400; replanning requires fresh approval
[agent] deterministic tag matching: anthotype-1200, cyanotype-masterclass-1000, darkroom-1030, print-room-1130, print-room-1600, sun-print-1100
[Modal] dispatch 6 score_candidate job(s), one per candidate
[Modal] anthotype-1200: feasible=False, U_A=5, U_B=0, product=0
[Modal] cyanotype-masterclass-1000: feasible=False, U_A=4, U_B=0, product=0
[Modal] darkroom-1030: feasible=True, U_A=4, U_B=3, product=12
[Modal] print-room-1130: feasible=True, U_A=7, U_B=6, product=42
[Modal] print-room-1600: feasible=False, U_A=0, U_B=6, product=0
[Modal] sun-print-1100: feasible=True, U_A=5, U_B=4, product=20
[agent] Nash winner: Beginner cyanotype workshop | The Print Room, Peckham, London, Saturday 11:30–13:00 | £16 each
[consent] plan print-room-1130: Alex=yes, Maya=yes
[plan] accepted in this demo: print-room-1130 (no reservation created)
```

[Modal run dashboard](https://modal.com/apps/banana-ccv/main/ap-xxSmGHFJKEuJheZJqdYdGt) (requires workspace access).

## Integration surfaces

### 1soul Agent Integration — proposed handoff

The film starts with an **existing** 1soul match. Soulprint does not replace 1soul's identity or matching layer. With an approved integration, a 1soul agent would start a Soulprint session from an opted-in introduction using an opaque match reference, two participant handles and consent scope. The adapter should verify the source, audience and expiry of the grant and require each party's opt-in; a match is not consent to compare data.

Each participant's client would curate and compare picks without handing its watchlist to 1soul or the planner. The return channel would be limited to session status and, after both authorise sharing, the agreed hook or proposal fields. Keep reveal, plan approval and provider writes as separate scopes. This is a proposed contract, **not** a claim about an available 1soul endpoint or a shipped integration.

### Matchmaker Agent — from common ground to action

The matchmaker agent adds a low-pressure reason to meet, not a global similarity score. It consumes a mutually released hook plus candidate-fit signals, rejects any option either side vetoes, and proposes an action both could take. A decline ends that proposal. If no feasible options remain, the right result is “no plan” or a request for permission to widen the search, never relaxation of a private constraint. A host move reruns the planning stages, not discovery or reveal.

### Modal General Track — candidate execution

Independent scoring jobs fit a parallel fan-out, with no shared user state inside the scoring function. The local and cloud paths call the same pure scorer. A heavier version could use isolated, bursty workers to normalise listings, check public provider slots, or batch a small experience-ranker trained on synthetic and separately opted-in pairwise preferences. A learned utility may rank feasible choices; it would not override hard vetoes or approvals. No trained model or benchmark is included.

## Production privacy design

| Boundary | Intended payload | Residual risk |
| --- | --- | --- |
| Participant clients ↔ comparison | Audited PSI messages and a coarse match output | Set size, traffic timing and repeated queries can disclose information |
| Consent gate → shared space | One jointly authorised, non-sensitive hook | A rare positive can itself identify a person or reveal a preference |
| Personal agents → scoring workers | Minimal per-candidate outputs; preferably only scoped votes or approved utility signals | Repeated results can bound someone's budget, availability or travel |
| Approved plan → provider | Exact slot, party size and required contact details | Booking requires identity and data retention at the provider |

**Two-device PSI.** At the protocol level the [companion implementation](https://github.com/Banana-CCV/soulprint) illustrates semi-honest Diffie–Hellman PSI in the RFC 3526 2048-bit group. Each side maps a canonical ID to a group element and blinds it with a fresh secret exponent; the two exponentiations commute, so double-blinded representations agree for common IDs. Its cardinality pass shuffles the returned sequence to break positional correspondence; a fresh reveal pass, gated by both approvals, lets each party map a matched element back to its own input. It still exposes sizes and counts under that protocol's assumptions. That companion also models revision-scoped approvals and booking readback against a fixture provider; this repo does not execute those components.

**Before using real data:** prefer an audited PSI implementation with an explicit malicious-party threat model. Use canonical public identifiers, default-exclude sensitive categories, and omit queries, history timestamps, locations and private URLs. Bind each operation to authenticated, committed selections; cap and pad input sizes, limit repeated comparisons and expose only a threshold result where supported by the protocol. Enforce the separate reveal permission at the protocol boundary, not just in a disabled button. A compromised endpoint can still see its own inputs; revocation cannot unshare something already seen. No central raw-history store is needed.

**Keep planning and cloud access narrow.** Where possible, evaluate FreeBusy windows and travel locally and share only what a candidate needs. Provider or cloud tooling should not see browsing history. Keep payloads out of durable logs; treat Modal container isolation as an execution boundary, not confidential computing. For a richer planner, moving public listing normalisation into Modal and keeping all personal vetoes on device is a lower-disclosure alternative to sending the current candidate-specific signal bundles.

See [the implemented worker contract and threat model](docs/ARCHITECTURE.md).

## Quickstart

From the repository root, with Python 3.10+ (3.11+ recommended for Modal):

```sh
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m soulprint.demo --local
python -m pytest -q
```

Add `--interactive` to the demo to supply both participants' decisions in the terminal. For the cloud path:

```sh
modal setup
modal run soulprint/app.py
```

Leave `ANTHROPIC_API_KEY` unset to reproduce the deterministic shortlist. Set it to opt into Claude shortlisting; `SOULPRINT_CLAUDE_MODEL` overrides the model. A failed request or invalid shortlist falls back to deterministic matching.

| Path | Responsibility |
| --- | --- |
| [`soulprint/overlap.py`](soulprint/overlap.py) | Local blinding and distinct comparison/reveal gates |
| [`soulprint/agent.py`](soulprint/agent.py), [`soulprint/scoring.py`](soulprint/scoring.py) | Shortlist, candidate-local signals, utilities and Nash selection |
| [`soulprint/demo.py`](soulprint/demo.py), [`soulprint/app.py`](soulprint/app.py) | Consent and replan loop, local and Modal execution |
| [`demo_data/`](demo_data/) | Fictional cyanotype catalog including the updated feed |
| [`tests/`](tests/) | Blinding, consent, vetoes, shortlisting and recovery tests |

[MIT License](LICENSE)
