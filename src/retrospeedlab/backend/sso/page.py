from html import escape
from pathlib import Path

from fastapi.responses import HTMLResponse

NOINDEX = {"X-Robots-Tag": "noindex, nofollow"}
LOGO_PATH = "/images/branding/logo-192.png"
FAVICON_PATH = "/images/branding/favicon.png"
FONTS = Path(__file__).with_name("fonts")
FONTS_PATH = "/fonts"
STYLE = """
@font-face{font-family:'Josefin Sans';font-weight:400;font-display:swap;
src:url('/fonts/JosefinSans-Regular.woff2') format('woff2')}
@font-face{font-family:'Josefin Sans';font-weight:700;font-display:swap;
src:url('/fonts/JosefinSans-Bold.woff2') format('woff2')}
@font-face{font-family:'Limelight';font-weight:400;font-display:swap;
src:url('/fonts/Limelight-Regular.woff2') format('woff2')}
@font-face{font-family:'Silkscreen';font-weight:700;font-display:swap;
src:url('/fonts/Silkscreen-Bold.woff2') format('woff2')}
:root{color-scheme:dark;--ink:#120f12;--velvet:#1d171c;--brass:#e6b85c;--copper:#a85d35;--copper-dark:#63351f;
--mint:#61e7cf;--ivory:#fff8e8;--muted:#c8bda9;--alarm:#ff8a7a}
*{box-sizing:border-box}
body{margin:0;min-height:100vh;display:flex;align-items:center;justify-content:center;padding:1.5rem;color:var(--ivory);
font:17px 'Josefin Sans',sans-serif;
background:radial-gradient(ellipse at 50% -15%,rgba(230,184,92,.18),transparent 42%),
radial-gradient(ellipse at 5% 50%,rgba(97,231,207,.07),transparent 30%),
radial-gradient(ellipse at 95% 80%,rgba(176,49,80,.1),transparent 34%),var(--ink)}
main{position:relative;width:min(100%,24rem);padding:2.5rem 1.5rem;text-align:center;
border:1px solid rgba(230,184,92,.55);
background:radial-gradient(circle at 10px 10px,var(--copper) 0 2px,#342019 2.5px 4px,
transparent 4.5px),radial-gradient(circle at calc(100% - 10px) calc(100% - 10px),var(--copper) 0 2px,#342019 2.5px 4px,
transparent 4.5px),linear-gradient(135deg,rgba(255,240,184,.035),transparent 35%),rgba(29,23,28,.94);
box-shadow:inset 0 0 0 4px var(--velvet),inset 0 0 0 5px rgba(230,184,92,.16),6px 6px 0 rgba(99,53,31,.72),
0 18px 42px rgba(0,0,0,.34);clip-path:polygon(0 12px,12px 0,calc(100% - 12px) 0,100% 12px,100% calc(100% - 12px),
calc(100% - 12px) 100%,12px 100%,0 calc(100% - 12px))}
main::after{position:absolute;top:0;right:1.25rem;left:1.25rem;height:2px;content:'';opacity:.75;
background:linear-gradient(90deg,transparent,var(--brass),transparent)}
img{width:5.5rem;height:5.5rem}
h1{margin:1rem 0 .5rem;font:400 clamp(1.6rem,7vw,2rem) 'Limelight',Georgia,serif;letter-spacing:.04em}
p{margin:0 0 1.75rem;color:var(--mint);font:700 .72rem 'Silkscreen',monospace;letter-spacing:.28em;
text-transform:uppercase}
p.note{margin:-.75rem 0 1.5rem;color:var(--alarm);font:700 1rem 'Josefin Sans',sans-serif;letter-spacing:0;
text-transform:none}
a{display:inline-flex;align-items:center;justify-content:center;min-height:2.75rem;padding:.65rem 1.15rem;
border:1px solid var(--brass);background:var(--brass);color:var(--ink);box-shadow:4px 4px 0 var(--copper-dark);
font:700 .78rem 'Silkscreen',monospace;letter-spacing:.12em;text-decoration:none;text-transform:uppercase;
clip-path:polygon(0 7px,7px 0,calc(100% - 7px) 0,100% 7px,100% calc(100% - 7px),calc(100% - 7px) 100%,7px 100%,
0 calc(100% - 7px));
transition:160ms ease}
a:hover,a:focus-visible{background:var(--mint);border-color:var(--mint);box-shadow:2px 2px 0 var(--copper-dark);
transform:translate(2px,2px);outline:none}
"""


def sign_in_page(site: str, note: str | None, action: str | None) -> HTMLResponse:
    note_line = "" if note is None else f'<p class="note">{escape(note)}</p>'
    button = "" if action is None else f'<a href="{escape(action)}">Sign in with Discord</a>'
    html = f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="robots" content="noindex, nofollow">
<title>RetroSpeedLab</title>
<link rel="icon" type="image/png" href="{site}{FAVICON_PATH}">
<style>{STYLE}</style>
</head>
<body>
<main>
<img src="{site}{LOGO_PATH}" alt="">
<h1>RetroSpeedLab</h1>
<p>Owner sign-in</p>
{note_line}
{button}
</main>
</body>
</html>
"""
    return HTMLResponse(html, headers=NOINDEX)
