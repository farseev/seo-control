# Staging branch for impact-capital.vc

Website files only. The button "Sync from staging branch" in the Actions tab of impact-capital/website copies `src/` and `dist/` from this branch over its branch `main`, then publishes `dist/` to `gh-pages`, the live site. It adds and overwrites files and never deletes any.

- Put in only the files that are new or changed, at the same paths as in impact-capital/website.
- `.sync-commit-message` holds a one-line message for the commit.
- This file and everything outside `src/` and `dist/` is ignored.
- This branch is public.
