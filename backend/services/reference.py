"""Reference preferences are candidate theme tokens until the client confirms."""
from pathlib import Path

from PIL import Image, UnidentifiedImageError

from backend.schemas import Theme
from ml.inference.reference_theme import infer_theme

MAX_BYTES = 6 * 1024 * 1024
MAX_PIXELS = 12_000_000


def save_screenshot(stream, folder: Path, index: int) -> str:
    path = folder / f'{index}.png'
    data = stream.read(MAX_BYTES + 1)
    if len(data) > MAX_BYTES:
        raise ValueError('A screenshot may be at most 6 MiB.')
    from io import BytesIO
    try:
        with Image.open(BytesIO(data), formats=['PNG', 'JPEG', 'WEBP']) as im:
            if im.width * im.height > MAX_PIXELS or getattr(im, 'n_frames', 1) != 1:
                raise ValueError('Choose a still screenshot of at most 12 megapixels.')
            # Normalize orientation, strip metadata, and use a server-generated path.
            from PIL import ImageOps
            ImageOps.exif_transpose(im).convert('RGB').save(path)
    except (UnidentifiedImageError, OSError, Image.DecompressionBombError) as exc:
        raise ValueError('Invalid PNG, JPEG or WebP screenshot.') from exc
    return str(path)


def propose_theme(image_paths: list[str], spec: dict) -> dict:
    evidence = infer_theme(image_paths)
    theme = Theme.model_validate({**spec['theme'], **evidence['theme']}).model_dump()
    return {**evidence, 'theme': theme}
