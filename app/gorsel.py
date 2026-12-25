"""Uygulamanin otel cizimi: 100 pencere = 100 benzer rezervasyon, sonen pencere = beklenen iptal."""
import random

SUTUN, SATIR = 20, 5
# Pencereler hep ayni karisik sirayla soner, boylece olasilik artinca isiklar tek tek azalir.
SONME_SIRASI = random.Random(7).sample(range(SUTUN * SATIR), SUTUN * SATIR)

STIL = """<style>
.block-container {max-width: 1320px; padding-top: 4.5rem;}
@media (min-width: 60rem) and (min-height: 34rem) {
  [data-testid="stColumn"]:has(.otel) {position: sticky; top: 4.5rem; align-self: flex-start;}
}
[data-testid^="stBaseButton-primary"], [data-testid^="stBaseButton-primary"] p {color: #17264D !important; font-weight: 700;}
.otel svg {display: block; width: 100%; height: auto; border-radius: 14px;}
.otel .sonuk {fill: #22335F; animation: sonme .7s ease-out;}
@keyframes sonme {from {fill: #FFC65C;}}
@media (prefers-reduced-motion: reduce) {.otel .sonuk {animation: none;}}
</style>"""


def _sehir():
    """Sehir oteli: arkada Lizbon tepeleri ve evleri."""
    evler, x = [], -10
    r = random.Random(3)
    while x < 1100:
        en, boy = r.randint(45, 85), r.randint(70, 150)
        y = 372 - boy
        evler.append(f'<path d="M{x} 372V{y}l{en / 2} -22l{en / 2} 22V372z"/>')
        x += en
    return f'<g fill="#3B3F78">{"".join(evler)}</g><rect y="368" width="1100" height="52" fill="#1B2A55"/>'


def _palmiye(x, boy):
    y = 378 - boy
    yapraklar = "".join(
        f'<path d="M{x} {y}q{dx / 2} {dy - 22} {dx} {dy}q{-dx / 2} {-14} {-dx} {-dy}z"/>'
        for dx, dy in [(-58, 22), (-44, -8), (44, -8), (58, 22), (-26, 40), (26, 40)])
    return (f'<path d="M{x - 4} 378q8 {-boy / 2} 2 {-boy}h5q6 {boy / 2} 1 {boy}z" fill="#2A3563"/>'
            f'<g fill="#22475C">{yapraklar}</g>')


def _tatil():
    """Tatil oteli: arkada deniz, iki yanda palmiyeler."""
    isilti = "".join(f'<rect x="{x}" y="{y}" width="{en}" height="2.5" rx="1"/>'
                     for x, y, en in [(965, 312, 70), (945, 326, 110), (978, 340, 46), (958, 354, 84)])
    return ('<rect y="300" width="1100" height="80" fill="#33518C"/>'
            f'<g fill="#FFE3B0" opacity=".55">{isilti}</g>'
            '<rect y="372" width="1100" height="48" fill="#1B2A55"/>'
            + _palmiye(70, 170) + _palmiye(150, 120) + _palmiye(965, 130) + _palmiye(1040, 180))


def otel_ciz(olasilik, otel):
    """Olasilik 0.53 ise 53 pencere sonuk cizilir."""
    sonuk = set(SONME_SIRASI[:round(olasilik * 100)])
    pencereler = []
    for i in range(SUTUN * SATIR):
        x = 226 + (i % SUTUN) * 33
        y = 148 + (i // SUTUN) * 38
        sinif = ' class="sonuk"' if i in sonuk else ' fill="#FFC65C"'
        pencereler.append(f'<path d="M{x} {y + 26}v-17a8.5 8.5 0 0 1 17 0v17z"{sinif}/>')
    cini = "".join(f'<path d="M{x} 352l8 -8l8 8l-8 8z"/>' for x in range(210, 884, 16) if not 506 < x < 586)
    arka = _sehir() if otel == "City Hotel" else _tatil()
    aciklama = f"{len(sonuk)} penceresi sönük, {100 - len(sonuk)} penceresi yanan otel çizimi"
    cizim = f"""<div class="otel"><svg viewBox="60 24 1000 396" role="img" aria-label="{aciklama}">
<defs><linearGradient id="gok" x1="0" y1="0" x2="0" y2="1">
<stop offset="0" stop-color="#1D2F63"/><stop offset=".55" stop-color="#6A5A9C"/><stop offset=".9" stop-color="#F2A07E"/>
</linearGradient></defs>
<rect width="1100" height="420" fill="url(#gok)"/><circle cx="1000" cy="76" r="30" fill="#FFE9C4"/>
{arka}
<rect x="196" y="112" width="708" height="268" fill="#DCE3F2"/>
<path d="M184 112L210 84H890L916 112z" fill="#B5573F"/>
<rect x="196" y="338" width="708" height="42" fill="#F4F6FB"/><g fill="#3F73B8">{cini}</g>
<path d="M524 380v-20a26 26 0 0 1 52 0v20z" fill="#8A3F2E"/><path d="M532 380v-19a18 18 0 0 1 36 0v19z" fill="#FFC65C"/>
<g fill="#8F9BBC">{"".join(f'<rect x="206" y="{174 + s * 38}" width="688" height="2.5"/>' for s in range(SATIR))}</g>
{"".join(pencereler)}
</svg></div>"""
    return cizim.replace("\n", "")
