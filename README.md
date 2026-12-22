# Print Shelf

A personal MakerWorld review gallery for collection 41402640. Only the files in docs are published. Public Pages exposes these files, including the collection snapshot. Never commit your browser backup or a session cookie.

## Open a private copy

Open Actions → Print Shelf → a completed run → Artifacts → PrintShelf. Extract the ZIP and open PrintShelf.html in a desktop browser. It includes the collection, uses the internet for thumbnails, and stores edits in that browser. Reuse the same file path and export your edits before replacing a copy. File storage varies by browser. If a scheduled fetch fails, check the last checked date in the download. GitHub does not run HTML from a private repository file viewer.

## Deployment

Keep the repository private. Use main as the default branch. Enable GitHub Actions. If the account supports Pages for private repositories, choose Settings → Pages → GitHub Actions. Add the Actions repository variable ENABLE_PAGES with value true. Run Actions → Print Shelf → Run workflow with refresh unchecked for the first deployment. The deployment summary provides the actual address. Leave ENABLE_PAGES unset if Pages is unavailable. The daily collection job can still run.

## Refresh

At 06:17 UTC each day, and on manual runs with refresh checked, Chromium reads public model links, names and preview URLs. Only a complete validated collection replaces the snapshot. Changes to main publish the existing snapshot without scraping. The daily status update produces a dated commit. Private Actions minutes apply. Check failed runs in Actions. MakerWorld may ask for human verification. In that case the last good site stays online. Use Import models to add recent links locally or rerun later. The job does not solve challenges or use login cookies.

## Personal data

Favourites, categories, notes and queue are browser-local. In the previous dashboard choose Export backup, then Load backup on the new site before making local changes. Loading replaces local edits. New collection IDs merge on page load. Models removed upstream remain in your personal shelf until removed manually. GitHub project sites under the same hostname share browser storage.

## Local checks

Run python3 scripts/refresh.py --check then python3 -m http.server 8000 --directory docs and visit http://localhost:8000. To fetch, install the Playwright version from the workflow and Chromium, then run python3 scripts/refresh.py.
