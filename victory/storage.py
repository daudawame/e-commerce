from whitenoise.storage import CompressedManifestStaticFilesStorage


class ForgivingCompressedManifestStaticFilesStorage(CompressedManifestStaticFilesStorage):
    """Manifest storage that won't 500 the whole site when collectstatic hasn't run.

    Render builds should run `collectstatic --noinput`, which produces the hashed
    manifest in STATIC_ROOT. If the manifest is missing or stale (e.g. build step
    was skipped), fall back to the unhashed asset name instead of raising
    ValueError and returning HTTP 500 for pages that reference static files.
    """

    manifest_strict = False

    def stored_name(self, name):
        try:
            return super().stored_name(name)
        except ValueError:
            # Missing/stale manifest entry: serve the original static path.
            return name

    def hashed_name(self, name, content=None, filename=None):
        try:
            if content is None and filename is None:
                return super().hashed_name(name)
            if filename is None:
                return super().hashed_name(name, content)
            return super().hashed_name(name, content, filename)
        except ValueError:
            return name
