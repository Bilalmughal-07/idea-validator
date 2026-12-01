# GitHub workflow state — 2026-12-01

## Readback

- Repository: `Bilalmughal-07/idea-validator`
- Default branch: `main`
- Required default branch: `main`
- `main` exists at `2de1b3d79d669ad6cc507acd5d99eb70824f2eff`
- GitHub branch listing reports `main` as unprotected.
- The detailed branch-protection endpoint returned HTTP 403 because GitHub requires Pro for branch
  protection on this private repository.

## Required administrator action

Enable GitHub Pro or make the repository public, then protect `main` against direct pushes. Require
the quality workflow and one review from the other member before merge. This evidence is intentionally marked
`verified: false`; no protected-main claim is made until a fresh GitHub readback proves it.
