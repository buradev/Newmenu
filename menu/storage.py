from cloudinary_storage.storage import MediaCloudinaryStorage


class SafeMediaCloudinaryStorage(MediaCloudinaryStorage):
    """Cloudinary media storage that rewinds uploaded files before upload."""

    def _save(self, name, content):
        if hasattr(content, "seek"):
            try:
                content.seek(0)
            except Exception:
                pass
        return super()._save(name, content)
