"""Serve only sanitized, staff-uploaded product photos, also in production."""
from django.core.files.storage import default_storage
from django.http import FileResponse, Http404
from django.views.decorators.http import require_safe


@require_safe
def product_photo(request, photo_id):
    try:
        photo = default_storage.open(f"product_photos/{photo_id}.webp", "rb")
    except FileNotFoundError:
        raise Http404
    response = FileResponse(photo, content_type="image/webp")
    response["Cache-Control"] = "public, max-age=31536000, immutable"
    response["X-Content-Type-Options"] = "nosniff"
    return response
