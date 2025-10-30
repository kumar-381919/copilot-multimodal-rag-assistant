import os
from werkzeug.utils import secure_filename

# Allowed extensions and max size (25 MB)
ALLOWED_EXTENSIONS = {'.txt', '.md', '.docx', '.pdf', '.csv', '.xlsx', '.png', '.jpg', '.jpeg', '.mp4'}
MAX_FILE_SIZE = 25 * 1024 * 1024


def allowed_file(filename: str) -> bool:
    ext = os.path.splitext(filename)[1].lower()
    return ext in ALLOWED_EXTENSIONS


def ensure_user_upload_dir(base_dir: str, user_id: str) -> str:
    path = os.path.join(base_dir, 'uploads', user_id)
    os.makedirs(path, exist_ok=True)
    return path


def save_uploaded_file(file_storage, upload_dir: str) -> str:
    filename = secure_filename(file_storage.filename)
    path = os.path.join(upload_dir, filename)
    file_storage.save(path)
    return path


def is_file_size_allowed(file_storage) -> bool:
    # werkzeug FileStorage may provide content_length
    try:
        file_storage.stream.seek(0, os.SEEK_END)
        size = file_storage.stream.tell()
        file_storage.stream.seek(0)
        return size <= MAX_FILE_SIZE
    except Exception:
        return True


def virus_scan_placeholder(path: str) -> bool:
    # Placeholder for integration with a virus scanner like ClamAV. Return True if clean.
    return True
