# CLAUDE.md

Gotcha (working name) is a payroll ghost-worker detection tool. It scores a payroll CSV against explainable rules, puts flagged records through human review, and pays only verified or cleared staff through Squad under maker-checker control.

- Stack: FastAPI + Supabase backend, Next.js 16 frontend.
- It is a clean rebuild of the hackathon project in `reference/ghostbuster/`. That folder is read-only and git-ignored: never modify it, and never copy its data rows, credentials or project identifiers.

## Docs live in `docs/`

At the start of every session, read:

1. `docs/README.md`: what each file is for and the update rules.
2. `docs/progress.md`: current phase, focus, blockers.
3. `docs/decisions.md`: settled decisions. Do not re-open an `Accepted` one without a new DEC entry.

The work plan is `docs/implementation_plan.md`. Phases P1–P7 equal build steps 1–7 (Linear PRO-5 to PRO-11). Do one phase per session.

## After every meaningful change

- Update `docs/progress.md` (checklist, current focus, last-updated line) and add a line to `docs/changelog.md`.
- Update whichever log the change touches:
  - `requirements.csv`: requirement `Status`.
  - `decisions.md`: new decisions.
  - `QA_Log.md`: test runs and bugs.
  - `Gap_analysis.md`: closed gaps.
  - `open_questions.md`: answers.
- If `docs/BRD.md` changes, keep `requirements.csv` consistent and run `python3 scripts/build_brd_pdf.py`.
- Name requirement IDs (FR-xxx, NFR-xxx, …) in commit messages.

## Non-negotiables

- No personal data (names, account numbers, NIN/BVN) in logs, error messages, fixtures or docs. Mask accounts as `******1234`.
- `MOCK_SQUAD` stays `true` by default; never weaken payout guards.
- The browser never queries Supabase tables; all data goes through the backend.
- Mark unverified statements `[ASSUMPTION]` and add the question to `docs/open_questions.md`; do not guess silently.
- Next.js 16 has breaking changes: read `frontend/node_modules/next/dist/docs/` before routing or middleware work.
