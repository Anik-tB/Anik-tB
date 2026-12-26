"""Render assets/hero-dark.svg and assets/hero-light.svg."""

import base64
from pathlib import Path

from morpho import CSS, butterfly

HERE = Path(__file__).resolve().parent
OUT = HERE.parent / "assets"


def font(name, file):
    data = base64.b64encode((HERE / "fonts" / file).read_bytes()).decode()
    return f"@font-face{{font-family:{name};src:url(data:font/woff2;base64,{data}) format('woff2');font-weight:400 700}}"


FONTS = font("Gloock", "gloock.woff2") + font("Figtree", "figtree.woff2")
THEMES = {"dark": ("#f2f0fa", "#a9a5bd"), "light": ("#17121f", "#565066")}

if __name__ == "__main__":
    fly = butterfly(935, 268, 148)
    for theme, (ink, soft) in THEMES.items():
        svg = f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1200 500" role="img" aria-label="Md Abu Sayum Anik, software engineer in Dhaka, beside a flying blue morpho butterfly">
<style>{FONTS}{CSS}.n{{font:400 104px Gloock,Georgia,serif;fill:{ink};letter-spacing:-1px}}.s{{font:500 29px Figtree,'Segoe UI',Helvetica,Arial,sans-serif;fill:{soft}}}</style>
<text class="n" x="12" y="165">Md Abu</text><text class="n" x="12" y="275">Sayum Anik</text>
<text class="s" x="16" y="342">Software engineer in Dhaka. I build full-stack</text><text class="s" x="16" y="380">and mobile apps, and fix bugs in open source.</text>
{fly}</svg>'''
        (OUT / f"hero-{theme}.svg").write_text(svg)
        print(theme, len(svg) // 1024, "KB")
