"""Image storage helpers with filename and path safety checks."""
from pathlib import Path
from uuid import uuid4
from werkzeug.utils import secure_filename

ALLOWED_EXTENSIONS = {"png", "jpg", "jpeg", "gif", "webp"}


def allowed_file(filename):
    return bool(filename and "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS)


def save_image(file_storage, upload_folder):
    if not file_storage or not (file_storage.filename or "").strip():
        return None
    original = secure_filename(file_storage.filename)
    if not original or not allowed_file(original):
        return None
    folder = Path(upload_folder).resolve()
    folder.mkdir(parents=True, exist_ok=True)
    suffix = Path(original).suffix.lower()
    filename = f"{uuid4().hex}{suffix}"
    destination = (folder / filename).resolve()
    if destination.parent != folder:
        raise ValueError("Neplatná cesta k obrázku.")
    file_storage.save(str(destination))
    return filename


def delete_image(filename, upload_folder):
    if not filename or not isinstance(filename, str) or filename.startswith(("http://", "https://")):
        return False
    # Only delete files directly inside the configured upload directory.
    safe_name = Path(filename).name
    if safe_name != filename:
        return False
    folder = Path(upload_folder).resolve()
    target = (folder / safe_name).resolve()
    if target.parent != folder or not target.is_file():
        return False
    try:
        target.unlink()
        return True
    except OSError:
        return False
