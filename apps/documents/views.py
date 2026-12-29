"""Permission-checked private document download view (never public static URLs)."""
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.http import FileResponse, Http404
from django.shortcuts import get_object_or_404

from .models import Document
from .services import record_document_access, user_can_access_document


@login_required(login_url="accounts:login")
def download_private_document(request, document_id):
    document = get_object_or_404(Document.objects.select_related("client__user"), id=document_id)
    if not user_can_access_document(request.user, document):
        raise PermissionDenied("You are not authorised to download this document.")
    if not document.file or not document.file.storage.exists(document.file.name):
        raise Http404("Document file not found.")

    record_document_access(document=document, actor=request.user, action="download", request=request)
    response = FileResponse(document.file.open("rb"), as_attachment=True, filename=document.original_filename)
    response["X-Content-Type-Options"] = "nosniff"
    return response
