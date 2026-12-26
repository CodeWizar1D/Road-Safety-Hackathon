# Safely update the existing GitHub repository

Target repository: `https://github.com/CodeWizar1D/Road-Safety-Hackathon`

## Important

This document describes a safe Git workflow for the actual clone. The submission folder may be a source export without `.git`; do not copy it over a newer clone blindly or remove the clone's `.git` directory. Inspect the remote and history first. The current project includes Stage 1–4 source and API-driven dashboard; the ESP32 is source/mock-tested only and SUMO is not integrated.

## Steps on Windows

1. Open the existing local clone and check for user changes before editing:

```powershell
git status --short --branch
git branch --show-current
git remote -v
git log --oneline -8
git fetch origin
git status --short --branch
```

2. Create a cleanup branch based on the latest `origin/main` (only after confirming the working tree is clean or preserving local work):

```powershell
git switch -c chore/safephase-final-cleanup origin/main
```

3. Run the documented tests/build, then inspect and stage only intended files:

```powershell
git diff --check
git status --short
git diff
git add README.md SUBMISSION_SCOPE.md MASTER_EXECUTION_PLAN.md REPOSITORY_MANIFEST.md PUSH_TO_GITHUB.md docs config tests
git diff --cached --check
git diff --cached
```

4. Commit and push the cleanup branch after review:

```powershell
git commit -m "docs: finalize SafePhase AI submission documentation"
git push -u origin chore/safephase-final-cleanup
```

5. Open a pull request to `main`. Fetch and inspect the latest `origin/main` before any merge. Never force-push, reset, delete branches or replace newer remote history. A direct fast-forward may be used only after confirming it cannot overwrite concurrent commits and repository rules permit it.

## Before pushing

- Do not include `.env`, API keys, passwords, private camera URLs or private CCTV clips.
- Do not add `node_modules`, `.venv`, model weights or generated build caches.
- If `git status` shows unexpected deletions or a branch other than the intended cleanup branch, stop and inspect before committing.
- The dashboard is API-driven and does not fabricate live detections/events. GitHub Pages hosts only the static frontend; it does not host FastAPI or reach a local `127.0.0.1` backend.
- Hardware stays disabled by default; physical ESP32 behavior is unverified. SUMO is not integrated. Do not claim field performance, camera accuracy, GPU inference or hardware validation without evidence.
