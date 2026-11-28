# nebikurtulus.info

Static copy of Nebi Kurtulus's portfolio, mirrored from the Webflow site and served by GitHub Pages at https://nebikurtulus.info.

- `scripts/build.sh` downloads every page of the Webflow site (images, videos and animation scripts stay on Webflow's CDN, so animations work unchanged).
- `scripts/postprocess.py` removes the RhytMix case study, fixes links and hides the Webflow badge.
- `.github/workflows/deploy.yml` runs both and publishes the result. Run it again from the Actions tab whenever the Webflow site changes.
