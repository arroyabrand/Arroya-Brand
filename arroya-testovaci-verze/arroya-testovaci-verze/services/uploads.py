"""Backward-compatible upload helpers; new code should use services.images."""
from services.images import allowed_file, save_image, delete_image


def save_uploaded_file(file_storage, upload_folder):
    return save_image(file_storage, upload_folder)


def remove_uploaded_file(filename, upload_folder):
    return delete_image(filename, upload_folder)
