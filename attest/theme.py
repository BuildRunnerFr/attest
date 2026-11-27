"""Identité visuelle commune au rapport et à Attest Studio.

Tout est embarqué : un rapport d'audit doit s'ouvrir hors ligne, dans la banque, sans rien charger d'ailleurs.
La police des titres (Space Grotesk, licence OFL) est donc incluse en base64 dans la page.
"""
import base64
from pathlib import Path

_FONT = Path(__file__).parent / "assets" / "space-grotesk.woff2"


def font_face() -> str:
    if not _FONT.exists():                       # sans le fichier, les titres retombent sur la police du système
        return ""
    data = base64.b64encode(_FONT.read_bytes()).decode()
    return ('@font-face{font-family:"Space Grotesk";src:url(data:font/woff2;base64,' + data
            + ') format("woff2");font-weight:300 700;font-style:normal;font-display:swap}')


# Jetons : une encre, un papier, une couleur de marque (indigo), et les trois couleurs qui ont un sens dans un audit.
TOKENS = """
:root{--ink:#0f1222;--text:#2e3446;--mute:#5d6475;--line:#e4e6ee;--line2:#cfd3df;--paper:#fff;--bg:#f3f4f9;--wash:#f6f6fb;
--brand:#4a3fe0;--brand-deep:#342bb0;--brand-soft:#eeedff;
--crit:#9f1239;--high:#c2410c;--med:#a16207;--low:#5d6475;
--ok:#0f7a4d;--ok-soft:#e3f5ec;--ko:#c0263b;--ko-soft:#fde8ec;--rev:#a16207;--rev-soft:#fdf3d9;
--display:"Space Grotesk","Helvetica Neue",Arial,sans-serif;
--sans:ui-sans-serif,system-ui,-apple-system,"Segoe UI",Roboto,"Helvetica Neue",sans-serif;
--mono:ui-monospace,"SF Mono",Menlo,Consolas,monospace;
--ease:cubic-bezier(.2,.8,.2,1)}
"""

# Cadenas dessiné au trait : une preuve scellée.
LOCK = ('<svg class="lock" viewBox="0 0 16 16" width="12" height="12" aria-hidden="true"><path d="M4.5 7V5a3.5 3.5 0 0 1 7 0v2" '
        'fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round"/><rect x="3" y="7" width="10" height="7" rx="2" '
        'fill="currentColor"/></svg>')
