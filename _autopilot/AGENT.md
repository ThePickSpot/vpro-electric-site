# Job-photo autopilot: runbook

Turns a finished job (photos + short note in Google Drive) into a project page on vproelectric.com.
Nothing is published without the owner's explicit "approve" in the Claude project thread.

## Intake
Drive: `V-PRO Jobs / 1 Inbox (drop new jobs here)` (folder id in config.json). One subfolder per job,
named "City - what we did", with photos (HEIC/JPG/PNG) and a short note (Google Doc or text).

## Nightly run (7 PM ET)
1. List subfolders of the inbox folder. Skip any folder id already in `jobs.json`.
2. For each new folder: read the note; download the photos (Drive connector saves them to /tmp/claude-tool-results/...).
   Copy them to a scratch dir outside the repo.
3. Write job.json (schema in build_project.py docstring). Rules:
   - Only facts from the note. City ONLY if the note names it. Unknown numbers -> ask, never invent.
   - No client names, street addresses, house numbers. Flag photos showing faces, plates, house numbers or brand logos.
   - Pick the strongest photo as hero, 4-9 photos total; alt text describes what is visible.
   - FAQs: 2-3, general and true; permit answer wording: "Yes. We handle permits and inspections for any work
     that requires them, and we'll explain exactly what your project needs during the walkthrough."
4. `git checkout -b job/<slug> origin/main` then `python3 -m pip install pillow-heif` (once) and
   `python3 _autopilot/build_project.py job.json <photos_dir>`. Non-zero exit = a guardrail failed: fix job.json or ask the owner.
5. Commit, push the branch, open a PR. Netlify deploy preview = https://deploy-preview-<PR#>--dainty-centaur-d9e203.netlify.app/projects/<slug>/
6. Post the preview link to the owner; set the job status "draft" in jobs.json (already done by the script).
7. Owner replies "approve" -> squash-merge the PR (live in <30 s), status "published". "change X" -> edit, rebuild, push.
8. Log the run in the Playbook sheet (V-PRO tab).

## Files
- config.json: per-business settings (services, cities, banned terms, Drive ids). New business = new config.
- build_project.py: renders the page, processes photos (EXIF/GPS stripped), updates /projects hub, city/service blocks, sitemap.
- check.py: guardrails (banned terms, license # count, street-address pattern).
- jobs.json: processed Drive folders and status.
