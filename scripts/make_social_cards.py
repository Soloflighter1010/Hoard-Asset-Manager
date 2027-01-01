"""The pictures a link to the website shows (Discord, X, Bluesky, messages): one card for each page, drawn as the app
looks, with the page's name on it. Hoard's logo, the page's tab, its title, the stores, and a shelf of tiles.

    python3 scripts/make_social_cards.py      draws site/img/social*.jpg (1200 × 630, as every site shows them), and each
                                              other language's in its folder of site/img/ (its pages take them from there)

Run it after changing a card's words below; the pictures are kept in the repository, so building the site needs
nothing more. Needs Playwright (as the tests do), and for the cards in Korean, a font with Hangul: Noto Sans CJK KR
(Ubuntu's fonts-noto-cjk), as the videos do.
"""
from __future__ import annotations

import base64
import html
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from site_chrome import LOGO, REPO  # noqa: E402
from site_translations import LANGS  # noqa: E402

SITE = REPO / "site"
OUT = SITE / "img"

# file: (the tab it shows, the title, the line under it). "" is the home page's card, social.jpg.
CARDS = {
    "": ("Library", "Your assets and projects, in one hoard", "The files you already have, beside the Unity projects you use them in. Free."),
    "docs": ("Docs", "Hoard docs", "Installing, signing in, every setting, Hoard for Unity, and answers to common questions."),
    "how-it-works": ("How it works", "How Hoard works", "From signing in to your stores to bringing your assets into Unity."),
    "trust": ("Trust", "How you can trust Hoard", "Your sign-ins stay on your computer. Check every point for yourself."),
    "changelog": ("What's new", "What's new in Hoard", "Every release, newest first: what changed and what was fixed."),
    "testers": ("Testers", "Hoard's testers", "The people who tested Hoard before its releases."),
    "credits": ("Credits", "Picture credits", "The creators whose products appear in Hoard's screenshots."),
    "ai": ("AI", "AI disclosure", "How Hoard is built with the help of AI, and how it's checked."),
    "stores": ("For stores", "Hoard and your store", "What Hoard does on your store, and how it keeps customers and platforms safe."),
    "set": ("Sets", "A shared set", "Everything in a set someone shared from Hoard, and where to buy each."),
    "press": ("Press kit", "Hoard press kit", "What Hoard is, the facts, its logo, colours and screenshots, free to use."),
}
# The same in the website's other languages: (the cards of the pages it has, its tiles' New and Update)
CARDS_IN = {
    "ja": ({
        "": ("ライブラリ", "アセットもプロジェクトも、ひとつの場所に", "手元のファイルを、それを使うUnityプロジェクトと並べて見られます。無料です。"),
        "docs": ("ドキュメント", "Hoardドキュメント", "インストール、各種設定、Hoard for Unity、Hoard for Blender、よくある質問。"),
        "how-it-works": ("しくみ", "Hoardのしくみ", "フォルダーを選ぶところから、Unityプロジェクトに入れるまで。"),
        "trust": ("信頼", "Hoardを信頼できる理由", "サインイン情報はあなたのコンピューターの中だけに。どれも自分で確かめられます。"),
        "testers": ("テスター", "Hoardのテスターの皆さん", "リリース前のHoardを試してくれた人たち。"),
        "credits": ("クレジット", "画像のクレジット", "Hoardのスクリーンショットに出てくる商品のクリエイターの皆さん。"),
        "ai": ("AI", "AIの使用について", "HoardがAIの助けをどう借りて作られ、どう確かめられているか。"),
        "stores": ("ストア向け", "Hoardとストア", "Hoardがストアですることと、お客さまとストアの安全を守るしくみ。"),
        "set": ("セット", "共有されたセット", "Hoardで共有されたセットの中身と、それぞれの買える場所。"),
        "press": ("プレスキット", "Hoardプレスキット", "Hoardの紹介、基本情報、ロゴ、色、スクリーンショット。自由に使えます。"),
    }, {"New": "新着", "Update": "アップデート"}),
    "ko": ({
        "": ("라이브러리", "에셋도 프로젝트도 한곳에", "이미 가진 파일을, 그걸 쓰는 Unity 프로젝트와 나란히 봐요. 무료예요."),
        "docs": ("문서", "Hoard 문서", "설치, 모든 설정, Hoard for Unity, Hoard for Blender, 자주 묻는 질문."),
        "how-it-works": ("동작 방식", "Hoard의 동작 방식", "폴더를 고르는 것부터 Unity 프로젝트에 넣는 것까지."),
        "trust": ("신뢰", "Hoard를 믿을 수 있는 이유", "로그인 정보는 내 컴퓨터에만 있어요. 하나하나 직접 확인할 수 있어요."),
        "testers": ("테스터", "Hoard의 테스터", "릴리스 전에 Hoard를 시험해 준 사람들."),
        "credits": ("출처", "그림 출처", "Hoard 스크린샷에 나오는 상품의 제작자들."),
        "ai": ("AI", "AI 사용 안내", "Hoard를 AI의 도움으로 어떻게 만들고 어떻게 확인하는지."),
        "stores": ("스토어용", "Hoard와 스토어", "Hoard가 스토어에서 하는 일, 그리고 고객과 플랫폼을 지키는 방법."),
        "set": ("세트", "공유된 세트", "누군가 Hoard에서 공유한 세트에 든 것과, 하나하나 살 수 있는 곳."),
        "press": ("프레스 키트", "Hoard 프레스 키트", "Hoard 소개, 기본 정보, 로고, 색, 스크린샷. 자유롭게 쓰세요."),
    }, {"New": "새 항목", "Update": "업데이트"}),
    "pt-BR": ({
        "": ("Biblioteca", "Seus assets e projetos em um só hoard", "Os arquivos que você já tem, ao lado dos projetos do Unity em que você os usa. Grátis."),
        "docs": ("Docs", "Documentação do Hoard", "Como instalar, cada configuração, o Hoard for Unity, o Hoard for Blender e respostas para dúvidas comuns."),
        "how-it-works": ("Como funciona", "Como o Hoard funciona", "Das pastas que você mostra a ele até os seus projetos do Unity."),
        "trust": ("Confiança", "Por que dá para confiar no Hoard", "Seus logins ficam no seu computador. Confira cada ponto por conta própria."),
        "testers": ("Testers", "Os testers do Hoard", "As pessoas que testaram o Hoard antes das versões saírem."),
        "credits": ("Créditos", "Créditos das imagens", "Quem criou os produtos que aparecem nas capturas de tela do Hoard."),
        "ai": ("IA", "Uso de IA", "Como o Hoard é feito com a ajuda de IA, e como isso é conferido."),
        "stores": ("Para lojas", "O Hoard e a sua loja", "O que o Hoard faz na sua loja, e como ele protege os clientes e a plataforma."),
        "set": ("Conjuntos", "Um conjunto compartilhado", "Tudo o que há em um conjunto que alguém compartilhou do Hoard, e onde comprar cada item."),
        "press": ("Kit de imprensa", "Kit de imprensa do Hoard", "O que é o Hoard, os fatos, o logo, as cores e as capturas de tela, livres para usar."),
    }, {"New": "Novo", "Update": "Atualização"}),
}

STORES = [("Booth", "#FF6259"), ("Gumroad", "#FF8AD8"), ("Payhip", "#95A0FF"), ("itch.io", "#7ED67A")]   # (the stores Hoard reads)
# the shelf: (hue of the picture, its letters, its store, a badge)
TILES = [(14, "OL", "#FF6259", "New"), (186, "UN", "#7ED67A", "Update"), (320, "DF", "#FF8AD8", ""),
         (232, "TH", "#95A0FF", ""), (110, "SI", "#7ED67A", "New"), (40, "YC", "#FF6259", ""),
         (270, "AV", "#95A0FF", ""), (160, "PR", "#FF6259", "Update"), (350, "WO", "#FF8AD8", ""),
         (200, "CL", "#95A0FF", ""), (60, "GE", "#7ED67A", "")]


def card(tab: str, title: str, line: str, badges: dict[str, str], lang: str = "en") -> str:
    """One page's social card, as HTML to draw: its tab, title and line beside Hoard's logo and a shelf of tiles, their
    badges in the card's language."""
    def font(name: str) -> str:   # inline: a page drawn from a string can't load files (the app's fonts: the site's have only Latin letters)
        return "data:font/woff2;base64," + base64.b64encode((REPO / "hoard" / "web" / "fonts" / name).read_bytes()).decode()
    stores = "".join(f'<span class="st"><i style="background:{c}"></i>{n}</span>' for n, c in STORES)
    tiles = "".join(
        f'<div class="tile"><div class="art" style="--h:{h}"><b>{t}</b>'
        f'{f"<span class=badge>{badges.get(b, b)}</span>" if b else ""}<i style="background:{c}"></i></div>'
        f'<div class="nm"></div><div class="cr"></div></div>' for h, t, c, b in TILES)
    return f"""<!doctype html><html lang="{lang}"><head><meta charset="utf-8"><style>
@font-face {{ font-family: Dela; src: url({font('DelaGothicOne-Regular.woff2')}); }}
@font-face {{ font-family: Zen; font-weight: 700; src: url({font('ZenMaruGothic-Bold.woff2')}); }}
@font-face {{ font-family: Zen; font-weight: 500; src: url({font('ZenMaruGothic-Medium.woff2')}); }}
* {{ box-sizing: border-box; margin: 0; }}
body {{ width: 1200px; height: 630px; overflow: hidden; position: relative; color: #F4EDE3; font: 500 26px/1.4 Zen;
  --cave: #211C18; background: #211C18; }}
.glow {{ position: absolute; inset: 0;
  background: radial-gradient(ellipse 16% 70% at 6% 112%, #FF625988, transparent 75%),
    radial-gradient(ellipse 16% 70% at 30% 112%, #FF8AD888, transparent 75%),
    radial-gradient(ellipse 16% 70% at 54% 112%, #95A0FF88, transparent 75%),
    radial-gradient(ellipse 16% 70% at 78% 112%, #7ED67A88, transparent 75%),
    radial-gradient(ellipse 30% 50% at 96% -10%, #F0B42933, transparent 70%); }}
.left {{ position: absolute; left: 68px; top: 56px; bottom: 56px; width: 600px; display: flex; flex-direction: column; }}
.logo svg {{ width: 236px; height: auto; display: block; }}
.logo .word path {{ fill: #F4EDE3; }}
.tab {{ align-self: flex-start; margin-top: 40px; padding: 6px 16px; border-radius: 11px; background: #2B2520;
  box-shadow: inset 0 0 0 1.5px #4A4037; font: 700 22px Zen; color: #F4EDE3; }}
h1 {{ margin-top: 18px; font: 400 60px/1.12 Dela; letter-spacing: 0; text-wrap: balance; }}
:lang(ja) h1 {{ font-size: 50px; line-height: 1.25; word-break: auto-phrase; }}
:lang(ja) p {{ word-break: auto-phrase; line-break: strict; }}
:lang(ko) body {{ font-family: Zen, "Noto Sans CJK KR"; word-break: keep-all; }}
:lang(ko) h1 {{ font: 900 54px/1.25 Dela, "Noto Sans CJK KR"; font-synthesis: none; }}
:lang(ko) :is(.tab, .badge) {{ font-family: Zen, "Noto Sans CJK KR"; }}
p {{ margin-top: 18px; color: #C9BDAE; font-size: 25px; text-wrap: pretty; max-width: 560px; }}
.stores {{ margin-top: auto; display: flex; gap: 8px; }}
.st {{ display: inline-flex; align-items: center; gap: 9px; padding: 7px 13px; border-radius: 11px; background: #2B2520cc;
  box-shadow: inset 0 0 0 1.5px #4A4037; font: 700 19px Zen; }}
.st i {{ width: 10px; height: 10px; border-radius: 3px; transform: rotate(45deg); }}
.shelf {{ position: absolute; left: 700px; top: -36px; width: 560px; display: grid; grid-template-columns: repeat(3, 1fr);
  gap: 24px 20px; transform: rotate(-8deg); transform-origin: 0 0; }}
.tile {{ display: flex; flex-direction: column; gap: 9px; }}
.tile:nth-child(3n+2) {{ transform: translateY(48px); }}
.art {{ position: relative; aspect-ratio: 1; border-radius: 16px; overflow: hidden; display: grid; place-items: center;
  background: linear-gradient(150deg, hsl(var(--h) 42% 44%), hsl(var(--h) 36% 26%));
  box-shadow: 0 18px 40px rgb(0 0 0 / .45), inset 0 0 0 1px rgb(255 255 255 / .06); }}
.art b {{ font: 400 50px/1 Dela; color: rgb(255 248 230 / .82); }}
.art i {{ position: absolute; left: 0; right: 0; bottom: 0; height: 6px; }}
.badge {{ position: absolute; left: 12px; top: 12px; padding: 2px 9px; border-radius: 7px; background: #F0B429;
  color: #2A1D00; font: 700 15px Zen; }}
.nm {{ height: 13px; width: 82%; border-radius: 6px; background: #F4EDE3; opacity: .85; }}
.cr {{ height: 10px; width: 54%; border-radius: 6px; background: #B3A695; opacity: .6; }}
</style></head><body><div class="glow"></div>
<div class="shelf">{tiles}</div>
<div class="left"><div class="logo">{LOGO}</div><div class="tab">{html.escape(tab)}</div>
<h1>{html.escape(title)}</h1><p>{html.escape(line)}</p><div class="stores">{stores}</div></div>
</body></html>"""


def main() -> int:
    """Draw every page's social card as a 1200 by 630 picture."""
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page(viewport={"width": 1200, "height": 630}, device_scale_factor=1)
        for lang, (cards, badges) in {"": (CARDS, {}), **CARDS_IN}.items():
            folder = OUT / LANGS[lang]["folder"] if lang else OUT
            folder.mkdir(exist_ok=True)
            for name, words in cards.items():
                page.set_content(card(*words, badges, lang or "en"), wait_until="load")
                page.evaluate("document.fonts.ready")
                out = folder / (f"social-{name}.jpg" if name else "social.jpg")
                page.screenshot(path=str(out), type="jpeg", quality=88)
                print(out.relative_to(REPO), out.stat().st_size)
        browser.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
