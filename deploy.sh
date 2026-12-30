#!/usr/bin/env bash

# Deploy the Hugo site to the Google Cloud Storage bucket that serves cjbarker.com.
# Uses `gcloud storage` (gsutil is legacy and leaves the gcloud CLI after March 2027:
# https://docs.cloud.google.com/storage/docs/gsutil_install).
#
#   ./deploy.sh            build and deploy
#   ./deploy.sh --dry-run  build, then show what the sync would upload/delete without changing the bucket

BUCKET=gs://cjbarker.com
PROJECT=cjbarker-website-1292

DRY_RUN=()
if [ "${1:-}" = "--dry-run" ]; then
    DRY_RUN=(--dry-run)
fi

if ! command -v gcloud >/dev/null 2>&1; then
    >&2 echo "gcloud CLI not found - install the Google Cloud CLI and run 'gcloud auth login'"
    exit 1
fi

# ensure right project settings
gcloud config set project "$PROJECT"

# Clear and recreate site
rm -rf public/
hugo

if [ ! -d "public" ]; then
    >&2 echo "public directory does not exist - unable to deploy"
    exit 2
fi

if [ ${#DRY_RUN[@]} -eq 0 ]; then
    # Enable public readable bucket: new objects readable by everyone
    gcloud storage buckets update "$BUCKET" --add-default-object-acl-grant=entity=allUsers,role=READER
    if [ $? -ne 0 ]; then
        >&2 echo "Unable to set public readable bucket"
        exit 3
    fi
fi

# Copy/sync files: mirror public/ to the bucket, deleting objects no longer in the build.
# --gzip-in-flight compresses text assets during upload only (objects are stored uncompressed).
cd public/
gcloud storage rsync . "$BUCKET" \
    --recursive \
    --delete-unmatched-destination-objects \
    --gzip-in-flight=html,css,js,xml,svg,txt \
    --cache-control="public,max-age=3600" \
    "${DRY_RUN[@]}"
if [ $? -ne 0 ]; then
    >&2 echo "Unable to copy files from public to bucket"
    exit 4
fi

if [ ${#DRY_RUN[@]} -gt 0 ]; then
    echo "Dry run: bucket unchanged"
    exit 0
fi

# Set index & 404 pages
gcloud storage buckets update "$BUCKET" --web-main-page-suffix=index.html --web-error-page=404.html
if [ $? -ne 0 ]; then
    >&2 echo "Unable to set index & 404 web pages"
    exit 5
fi

exit 0
