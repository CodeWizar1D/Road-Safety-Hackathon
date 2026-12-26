# Push this package to the existing GitHub repository

Target repository: `https://github.com/CodeWizar1D/Road-Safety-Hackathon`

## Important

The ZIP extracts to one folder named `Road-Safety-Hackathon`. It contains the project files but intentionally does not contain Git history (`.git`). Do not upload the ZIP file itself as a single file to GitHub. Extract it and copy the contents into your existing local clone so that its `.git` directory is preserved.

## Steps on Windows

1. Download and extract `SafePhase_AI_GitHub_Ready.zip`.
2. Open the extracted `Road-Safety-Hackathon` folder.
3. Open your existing local clone of `CodeWizar1D/Road-Safety-Hackathon` in another File Explorer window. It is the folder that contains the hidden `.git` directory.
4. Back up or commit any local changes you need to keep.
5. Copy all files and folders *inside* the extracted `Road-Safety-Hackathon` folder into the existing clone root. Merge folders and replace same-named files when asked. Do not copy a nested `Road-Safety-Hackathon` folder into the clone, and do not delete `.git`.
6. In VS Code, open the existing clone and choose Terminal -> New Terminal.
7. Check the repository and branch:

```powershell
git status
git branch --show-current
git remote -v
```

8. If the branch is `main` and the remote is the target repository, stage and review:

```powershell
git add -A
git status
```

9. Commit and push after reviewing the changed-file list:

```powershell
git commit -m "Add complete SafePhase AI project and submission package"
git push origin main
```

10. Verify the repository page and confirm `README.md`, `docs/`, `src/`, `submission/`, and `schemas/` are visible.

## Before pushing

- Do not include `.env`, API keys, passwords, private camera URLs or private CCTV clips.
- Do not add `node_modules`, `.venv`, model weights or generated build caches.
- If `git status` shows unexpected deletions or a branch other than `main`, stop and inspect before committing.
- The current Vite dashboard is a synthetic browser simulation. The AI, FastAPI, ESP32 and SUMO items are documented designs unless separately implemented and tested.
