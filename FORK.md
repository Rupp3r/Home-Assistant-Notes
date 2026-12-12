# Fork notes

This fork tracks published releases from [dimac-h/Home-Assistant-Notes](https://github.com/dimac-h/Home-Assistant-Notes).

## Local change

The integration does not register its Notes sidebar panel. The Lovelace card JavaScript resource is still registered, so dashboard cards continue to work.

The patch is implemented by `scripts/apply_sidebar_patch.py`.

## Automatic updates

The GitHub Actions workflow `.github/workflows/sync-upstream.yml` checks for a new upstream published release every six hours and can also be run manually. It merges the upstream release tag, reapplies the patch, validates Python and builds the frontend, then publishes the same version tag as a release in this fork.

HACS can use this repository as a custom repository. Select the integration category.
