# GenLayer Builder submission draft — SecondLook

Status: ready to submit after the Studionet deploy and one real judged
case. Do not submit with the placeholders still in place.

## Title

SecondLook — an appeals court for community bans, judged by AI consensus

## Category

Intelligent Contracts / Projects

## Short description

SecondLook gives banned community members a neutral second look. A case
stores the community, the member handle, the stated ban reason, a public
rulebook URL and a public evidence URL. GenLayer validators fetch both
pages, judge the ban against the community's own written rules, and reach
consensus on UPHOLD, REDUCE or OVERTURN, with a fairness score, the exact
rule cited and a short neutral reason.

## Why I built it

I have moderated small communities myself. The ban button is easy. Proving
to the member and to the rest of the mod team that the decision was fair
is the hard part, and appeals usually go back to the same person who
pressed the button. SecondLook is the public second opinion a mod team
can link to instead of re-arguing a case in chat for three days.

## Why GenLayer

Reading a rulebook, weighing chat evidence and deciding whether a
punishment was proportionate are judgement calls a normal contract cannot
make, and a single AI API call just moves the trust problem to whoever
ran the prompt. GenLayer validators fetch the same public pages, one
proposes a verdict, the others independently check it, and only an agreed
verdict is stored.

## What is real in this build

- Intelligent Contract in GenLayer Python:
  `create_case`, `judge_case`, `withdraw_case`, `get_case`,
  `get_verdict`, `get_case_count`, `find_case_by_evidence`.
- Deterministic safety before any AI call: public https URLs only
  (localhost, private-network literals and credentialed URLs rejected),
  field length caps, duplicate appeal rejection by appellant plus
  evidence hash, judged cases are final, only the creator can withdraw.
- Strict verdict schema with fixed score bands: UPHOLD 70–100, REDUCE
  40–69, OVERTURN 0–39. Malformed or self-contradictory verdicts store
  nothing and leave the case open.
- Prompt-injection defence: fetched pages are untrusted evidence and the
  judge is told to ignore instructions inside them.
- 15 local tests, all passing, with the GenLayer runtime stubbed at the
  same boundary validators cross on Studionet.
- Demo page with a clearly labelled local simulator of the verdict bands.
  It does not pretend to be an on-chain verdict.
- No funds are held or moved anywhere in the design.

## Links

- Repository: https://github.com/TOPvn1111/genlayer-second-look
  (push before submitting)
- Demo: https://topvn1111.github.io/genlayer-second-look/
  (enable GitHub Pages before submitting)
- Studionet contract: `DEPLOY_AND_FILL_ADDRESS`
- Sample judged case: `FILL_CASE_ID_AND_VERDICT_AFTER_DEPLOY`

## Evidence to attach

1. Screenshot of the deployed contract in GenLayer Studio.
2. Screenshot of one real `judge_case` transaction reaching consensus.
3. The stored verdict JSON for that case, read back with `get_verdict`.
4. Test output showing 15/15 passing.

## Honest limits

- The contract cannot unban anyone. Community mods keep that button.
- Evidence pages are public and can be edited later. The verdict records
  what validators saw at judging time.
- Handle ownership is not proven on-chain, so a verdict reads as "this
  evidence against these rules", not identity proof.
