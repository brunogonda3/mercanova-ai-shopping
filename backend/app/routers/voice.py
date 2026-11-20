"""Voz a texto con faster-whisper (local, gratis). El texto resultante se envía
al asistente como cualquier mensaje escrito."""
import os
import tempfile
import threading

from fastapi import APIRouter, File, UploadFile

from app.config import settings
from app.errors import DomainError

router = APIRouter(tags=["voz"])
_model = None
_lock = threading.Lock()
MAX_BYTES = 10 * 1024 * 1024


class TranscriptionError(DomainError):
    code, http_status = "transcription_error", 422


def _get_model():
    global _model
    with _lock:
        if _model is None:
            from faster_whisper import WhisperModel

            _model = WhisperModel(settings.whisper_model, device="cpu", compute_type="int8")
    return _model


@router.post("/voice/transcribe")
def transcribe(audio: UploadFile = File(...)):
    data = audio.file.read()
    if not data:
        raise TranscriptionError("El audio está vacío.")
    if len(data) > MAX_BYTES:
        raise TranscriptionError("El audio es demasiado largo (máximo 10 MB).")
    with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as f:
        f.write(data)
        path = f.name
    try:
        segments, _ = _get_model().transcribe(path, language="es", vad_filter=True)
        text = " ".join(s.text.strip() for s in segments).strip()
    except Exception:
        raise TranscriptionError("No se pudo procesar el audio. Probá grabar de nuevo.")
    finally:
        os.unlink(path)
    if not text:
        raise TranscriptionError("No se entendió el audio. Probá hablar más cerca del micrófono.")
    return {"text": text}
