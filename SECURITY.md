# Print Shelf security policy

## Scope

Security fixes apply to the current main branch. Treat source, commit history, Actions logs, downloads and the three files under docs as potentially public. Only public MakerWorld names, model URLs, preview URLs and collection counts and dates belong in a release.

## Your data

Favourites, categories, notes, queue order and printed history stay in browser storage. Backups contain personal information. Keep them outside Git and never attach them to issues. Other pages on the same origin can access browser storage. Avoid sensitive notes. Thumbnail requests go to MakerWorld's image server. Opening a model sends you to MakerWorld.

## Reporting a concern

Use GitHub's private vulnerability report option if available. Otherwise contact the owner privately or open a public issue asking for a private channel without disclosing details. Include a redacted description, affected revision and impact. Never send live credentials or private model data.

## Incident response

Pause affected publication and refresh jobs. Revoke exposed credentials immediately, review affected logs, artifacts and history, and notify the owner. Deleting the latest copy alone does not remove prior exposure. Restore a known good snapshot, repeat security checks and verify the deployed files before resuming.

## Release controls

Review changes to external services, workflow permissions and data handling. Require owner approval before expanding access. Reject incomplete imports and preserve the last verified collection. Automated pattern checks can miss secrets and do not replace manual review of changes and history.
