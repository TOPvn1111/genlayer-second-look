# Deploy and submit checklist

Everything below the line needs Nguyen's wallet signature or account.
Nothing here spends real money: Studionet uses test GEN only.

## 1. Push the repository

- Create `TOPvn1111/genlayer-second-look` on GitHub (public).
- Push this folder to `main`.
- Enable GitHub Pages from `main` root so `index.html` is the demo.

## 2. Deploy on Studionet (Nguyen signs)

- Open GenLayer Studio with the Portal wallet
  `0xcdb03744dea25519e7e490164016c724fc657df6`.
- Create a contract from `contracts/second_look.py` and deploy.
- Copy the contract address into `index.html` (`CONTRACT_ADDRESS`),
  `README.md` and `submission/builder-submission.md`, then push again.

## 3. Judge one real sample case (Nguyen signs)

Use public pages only. A safe sample: a public rules page and a public
evidence page that clearly shows a first offence banned without the
warning the rules promise.

- `create_case(...)` and note the returned case ID.
- `judge_case(case_id)` and wait for consensus to finalize.
- `get_verdict(case_id)` and screenshot the stored verdict.
- If consensus returns UNDETERMINED, judge again. The contract stores
  nothing on a malformed verdict, so a retry cannot corrupt the case.

## 4. Submit on the Portal

- Category: Intelligent Contracts or Projects, whichever the form offers
  for a deployed contract with a demo.
- Paste the title, description and links from
  `submission/builder-submission.md` with placeholders replaced.
- Attach the Studio screenshot, the finalized transaction, the verdict
  JSON and the 15/15 test output.
- Do not reuse the Accessibility Registry, Agent Setup Video or GenProof
  material. This is a separate project.
