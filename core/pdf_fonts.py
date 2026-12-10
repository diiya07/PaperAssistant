"""A font for Chinese / Japanese text in the PDF report.

The PDF library can only embed TrueType fonts, and shipping a CJK font would add many megabytes, so the app looks for
one that is already installed on this computer (common Windows, macOS and Linux locations) or at the path in the
PDF_CJK_FONT setting. The font is embedded as a subset, so the PDF looks the same in every viewer. When no font is
found, the PDF report says so and Chinese/Japanese characters are replaced by '?' (the Word and Markdown reports are
not affected).
"""
from __future__ import annotations

import os
from typing import Dict, List, Optional, Tuple

from core.security import get_logger, get_secret

log = get_logger()

_CANDIDATES: Dict[str, List[Tuple[str, int]]] = {
    "zh": [
        (r"C:\Windows\Fonts\msyh.ttc", 0), (r"C:\Windows\Fonts\simsun.ttc", 0), (r"C:\Windows\Fonts\simhei.ttf", 0),
        ("/System/Library/Fonts/STHeiti Medium.ttc", 0), ("/System/Library/Fonts/PingFang.ttc", 0),
        ("/Library/Fonts/Arial Unicode.ttf", 0), ("/System/Library/Fonts/Supplemental/Arial Unicode.ttf", 0),
        ("/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc", 0), ("/usr/share/fonts/truetype/wqy/wqy-microhei.ttc", 0),
        ("/usr/share/fonts/truetype/arphic/uming.ttc", 0), ("/usr/share/fonts/truetype/droid/DroidSansFallbackFull.ttf", 0),
    ],
    "ja": [
        (r"C:\Windows\Fonts\msgothic.ttc", 0), (r"C:\Windows\Fonts\meiryo.ttc", 0), (r"C:\Windows\Fonts\YuGothR.ttc", 0),
        ("/Library/Fonts/Arial Unicode.ttf", 0), ("/System/Library/Fonts/Supplemental/Arial Unicode.ttf", 0),
        ("/usr/share/fonts/opentype/ipafont-gothic/ipag.ttf", 0), ("/usr/share/fonts/truetype/fonts-japanese-gothic.ttf", 0),
        ("/usr/share/fonts/truetype/takao-gothic/TakaoGothic.ttf", 0), ("/usr/share/fonts/truetype/vlgothic/VL-Gothic-Regular.ttf", 0),
        ("/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc", 0), ("/usr/share/fonts/truetype/droid/DroidSansFallbackFull.ttf", 0),
    ],
}
_registered: Dict[str, Optional[str]] = {}


def _candidates(lang: str) -> List[Tuple[str, int]]:
    custom = (get_secret("PDF_CJK_FONT") or "").strip()
    extra = [(custom, 0)] if custom and custom.lower().endswith((".ttf", ".ttc")) else []
    return extra + _CANDIDATES.get(lang, [])


def font_name(lang: str) -> Optional[str]:
    """Name of a registered embeddable font for 'zh' or 'ja', or None when this computer has none."""
    if lang not in _CANDIDATES:
        return None
    if lang in _registered:
        return _registered[lang]
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont

    name = None
    for path, index in _candidates(lang):
        if not os.path.isfile(path):
            continue
        try:
            face = f"PA-CJK-{lang}"
            pdfmetrics.registerFont(TTFont(face, path, subfontIndex=index))
            pdfmetrics.registerFontFamily(face, normal=face, bold=face, italic=face, boldItalic=face)   # <b> must not fail
            name = face
            break
        except Exception as exc:                       # CFF-based or broken font: try the next one
            log.error("cjk font %s not usable: %s", os.path.basename(path), type(exc).__name__)
    _registered[lang] = name
    return name


def reset() -> None:
    """Forget the cached result (tests, or after installing a font)."""
    _registered.clear()
