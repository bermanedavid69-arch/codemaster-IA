import base64
import io
import sys
from datetime import datetime, timezone


MAX_CAPTURE_WIDTH = 1440
MAX_CAPTURE_HEIGHT = 900


def inspect_screen(include_image: bool = True) -> dict:
    """Capture the current Windows desktop locally and extract optional OCR text.

    No screenshot is written to disk or sent to a remote service.
    """
    if sys.platform != "win32":
        raise RuntimeError("La capture d'écran est disponible uniquement sous Windows.")

    try:
        import mss
        from PIL import Image
    except ImportError as exc:
        raise RuntimeError(
            "Dépendances de capture absentes. Installe requirements-screen.txt "
            "dans l'environnement Python existant."
        ) from exc

    with mss.mss() as capture:
        monitor = capture.monitors[1]
        shot = capture.grab(monitor)
        image = Image.frombytes("RGB", shot.size, shot.rgb)

    original_size = image.size
    image.thumbnail((MAX_CAPTURE_WIDTH, MAX_CAPTURE_HEIGHT))
    output = io.BytesIO()
    image.save(output, format="PNG", optimize=True)
    image_bytes = output.getvalue()

    ocr_text = ""
    ocr_status = "unavailable"
    try:
        import pytesseract
        ocr_text = pytesseract.image_to_string(image, lang="fra+eng", timeout=12).strip()
        ocr_status = "ok" if ocr_text else "empty"
    except ImportError:
        ocr_status = "pytesseract_missing"
    except Exception as exc:
        ocr_status = "error"
        ocr_text = f"OCR indisponible : {type(exc).__name__}"

    result = {
        "status": "ok",
        "captured_at": datetime.now(timezone.utc).isoformat(),
        "screen_size": {"width": original_size[0], "height": original_size[1]},
        "preview_size": {"width": image.width, "height": image.height},
        "ocr_status": ocr_status,
        "ocr_text": ocr_text[:12000],
        "image_mime_type": "image/png",
        "stored_on_disk": False,
        "sent_to_external_service": False,
    }
    if include_image:
        result["image_base64"] = base64.b64encode(image_bytes).decode("ascii")
    return result
