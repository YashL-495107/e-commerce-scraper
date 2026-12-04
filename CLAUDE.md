# Instructions for Claude Code

- Read `BRIEF.md` fully before doing anything. This repo is **Sample 1 only** (the production-grade e-commerce scraper).
- **Always read `PROGRESS.md` at the start of a session** (create it if it doesn't exist). Update it after every completed step with three sections:
  - **Done:** the steps completed so far.
  - **Decisions:** each decision made, with a one-line reason.
  - **Next:** the next step.

  Each session starts with no memory, so this file is how we keep continuity.
- **Stop and wait for my OK:**
  - after proposing target sites;
  - after the plan;
  - before Phase 4 extras.
- Build in small working steps. Run tests before each commit. Commit with clear messages.
- Never commit secrets, `.env` files or credential JSON. Never hardcode keys.
- If a network request to a site fails because of sandbox restrictions, tell me the exact domain. Don't work around it or fake the data.
- Local run instructions must work on **Windows PowerShell**. Code must also run on Ubuntu (GitHub Actions).
- I'm a student: explain non-obvious decisions briefly, without lecturing.
- Keep the output file paths in BRIEF.md section 5 stable, because a later dashboard repo depends on them.
