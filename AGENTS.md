# Instructions for all Print Shelf changes

Read SECURITY.md before editing. Apply these rules across this repository.

- Treat pasted markup, backups, remote data and pull requests as untrusted. Validate types, sizes and exact HTTPS destinations. Render titles and notes as text. Never execute remote markup or include analytics without approval.
- Keep favourites, notes, queue, categories, history and backups local. Keep credentials, cookies, signed URLs and home network or printer details out of Git, logs and artifacts. Never bypass verification or use a personal login in the refresh job.
- Publish only docs/index.html, docs/models.json and docs/status.json. Check all release inputs, including generated files, before upload. Preserve the last verified snapshot on failure. Never start a print or expose a device from this dashboard.
- Use read-only pull request checks without secrets. Do not run untrusted code with write credentials. Limit writes to verified snapshots on main and Pages permissions to the deploy job. Review dependency provenance, versions and workflow changes. Obtain explicit owner approval for new external data sharing, publication scope or permissions.
- Run python3 scripts/security.py and python3 scripts/refresh.py --check before release. Test invalid links, duplicates and unexpected private fields. For UI changes test search, category changes, favourites, queue persistence, backup restore and mobile layout. Check that offline and hosted outputs contain no personal state.
- Stop release on failure. Report risks, untested paths and any changes to permissions. Verify Actions results and the live deployment when enabled. Never suppress checks just to pass a build.
