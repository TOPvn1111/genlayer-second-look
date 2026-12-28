# Security notes

SecondLook holds no funds, so the risks are about verdict integrity and
validator safety, not theft.

## Threats and answers

**Prompt injection in evidence or rulebook pages.**
A member could publish an evidence page that tells the judge to overturn
the ban. The judge prompt wraps both pages as untrusted evidence and
instructs validators to ignore any instruction inside them. Validators
also re-check the leader verdict independently, so one fooled leader is
not enough.

**SSRF through submitted URLs.**
Validators fetch submitted URLs, so `create_case` only accepts public
https URLs. Localhost, `.local` hosts, private and loopback IPv4
literals, link-local addresses, embedded credentials and over-long URLs
are rejected deterministically before any fetch.

**Duplicate and spam appeals.**
One case per appellant handle plus evidence URL pair, enforced with a
stored hash. Field lengths are capped so a case record stays small.
A judged case cannot be judged again.

**Malformed or self-contradictory verdicts.**
The verdict must be strict JSON with a known decision, an integer
fairness score inside that decision's band, a cited rule and a reason of
sane length. The same check runs in the validator and again after
consensus. Anything malformed raises, stores nothing and leaves the case
open instead of recording a broken verdict.

**Score-band drift between validators.**
The mapping is fixed in code: UPHOLD 70–100, REDUCE 40–69, OVERTURN 0–39.
A leader cannot return UPHOLD with a score of 30 and hope validators
accept the vibe.

**Withdrawing someone else's case.**
Only the address that created a case can withdraw it, and only while it
is still open.

**Privacy.**
Only public pages can be evidence. The contract never asks for private
chat exports, emails or identity documents, and the demo warns users not
to publish private information to win an appeal.

## Known limits

- A public evidence page can be edited after the verdict. The verdict
  records what validators saw at judging time; communities that need
  stronger guarantees should archive the evidence page first.
- AI consensus can still be wrong on genuinely ambiguous cases. That is
  why the verdict carries a score, a cited rule and a reason a human mod
  team can review, instead of pretending to be a final court.
- Handle ownership is not proven on-chain. Anyone can open a case naming
  a handle, which is acceptable for a public second opinion but means
  the verdict should be read as "this evidence against these rules",
  not as identity proof.
