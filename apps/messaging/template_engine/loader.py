from pathlib import Path
from typing import Tuple, Optional

from django.conf import settings


BASE_PATH = Path(settings.BASE_DIR) / "apps/messaging/templates"


def load_template(
    *,
    category: str,
    channel: str,
    reason: str,
    version: Optional[str] = None,
) -> Tuple[str, str]:
    """
    Loads a template deterministically.

    Args:
        category: "failed_payment"
        channel: "email" | "whatsapp"
        reason: "insufficient_funds", "generic"
        version: optional ("v1", "v2")

    Returns:
        (template_content, template_name)
    """

    path = BASE_PATH / "recovery" / "types" / category / channel

    if not path.exists():
        raise FileNotFoundError(f"Template path not found: {path}")

    # ------------------------
    # 1. EXACT MATCH (reason + version)
    # ------------------------
    if version:
        exact = path / f"{reason}_{version}.txt"
        if exact.exists():
            return exact.read_text(encoding="utf-8"), exact.name

    # ------------------------
    # 2. LATEST VERSION (reason)
    # ------------------------
    candidates = sorted(path.glob(f"{reason}_v*.txt"))

    if candidates:
        latest = candidates[-1]  # highest version
        return latest.read_text(encoding="utf-8"), latest.name

    # ------------------------
    # 3. FALLBACK → GENERIC
    # ------------------------
    generic_candidates = sorted(path.glob("generic_v*.txt"))

    if generic_candidates:
        latest = generic_candidates[-1]
        return latest.read_text(encoding="utf-8"), latest.name

    # ------------------------
    # 4. HARD FAILURE
    # ------------------------
    raise FileNotFoundError(
        f"No templates found for category={category}, channel={channel}"
    )