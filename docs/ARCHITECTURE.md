# Soulprint architecture

The repository demonstrates one end-to-end task: find a meeting that respects two people's independent constraints, then find a replacement if that meeting disappears. All data is fictional; there is no provider integration or persistent state.

## Discovery and consent protocol

1. The CLI loads two fictional participant records into a **single trusted process**. The inputs model already-approved item IDs, not full histories. IDs are exact, stable strings; no fuzzy matching is performed.
2. Each set is deduplicated and converted to HMAC-SHA-256 tokens using a shared, random 32-byte key created for this run. The comparison operates on tokens; neither the tokens nor the key leave the process.
3. The CLI requires both comparison decisions before emitting the overlap count. The count does not disclose IDs.
4. A separate pair of decisions gates hook release. The CLI intersects both token sets with an explicit fixture hook allowlist, then resolves eligible IDs to human-readable labels. Other matching IDs remain undisclosed. Identity reveal is not implemented; Alex and Maya are sample display names.

## Agent loop and Modal fan-out

| Stage | Inputs | Output and location |
| --- | --- | --- |
| Shortlist | Shared hook labels, eligible catalog entries, local exclusion set | Up to twelve candidate IDs. The default ranks by tag matches and ID. Optional Claude chooses from the prefiltered entries via a validated tool response. |
| Prepare | Each candidate plus one participant's budget, free windows, travel limits/estimates and format ratings | Locally derives budget, availability and reachability booleans, the candidate format rating, and a short-trip flag; repeated separately for A and B. |
| Score | Candidate ID and the two candidate-specific signal bundles | One invocation of `soulprint.app.score_candidate` per candidate via Modal `starmap`; returns ID, mutual feasibility, and two utilities. There is no Modal call in local mode. |
| Negotiate | Worker results | On the caller, discard infeasible entries, then select the largest utility product (zero disagreement baseline; ties by ID). |
| Approve / replan | Proposed ID, two separate decisions, simulated host update | The prototype records acceptance in its trace only. When the host moves the accepted 14:00 slot, it excludes that ID, shortlists and scores the replacement catalog, and asks for fresh approval. |

A person's score is zero when any hard constraint fails; otherwise it is 1 + their sample format rating + 1 for trips of 25 minutes or less. Budget and travel limits are inclusive. A candidate must fit entirely inside one free interval. The fixture uses fixed-width ISO timestamps with the same GMT offset for all entries, so ordering can be compared directly. Ratings and travel threshold are illustrative rules, not a trained or empirically calibrated model.

The worker applies the same pure function as the local executor. Jobs have no cross-candidate dependencies; job count is not a promise about how many worker containers Modal will use. The shortlist and final Nash choice run on the caller, not in Modal.

## Threat model and non-goals

- **HMAC is not PSI.** The CLI models both parties in one trusted process. A malicious host or anyone with the key could enumerate guessable IDs; this is not an implementation of distributed private set intersection or protection from another party who has the key. Per-run keys limit token linkage across separate runs, not within one run.
- **The CLI simulates the users.** The default uses scripted yes responses. Interactive mode collects two decisions in one terminal and shows both sample names and scores to the operator. It provides no party authentication, enforcement across devices, abuse controls or secure storage.
- **Cloud minimisation is not zero disclosure.** Claude, if enabled, sees released hooks and sample catalog data. Modal sees candidate-specific bits and scores; an observer with catalog knowledge could infer some preferences or constraints, especially across candidates. Neither gets raw item IDs, token sets, the matching key, calendar windows, budget ceilings, or exact travel minutes from the demo.
- **No external action.** Prices and schedules are fixture data. No calendar is read or written, and no booking, payment, live reservation, or provider receipt is created. A production system would need authenticated consent, probing controls and an audited two-party protocol before using real histories.
