"""How the website's docs are cut into pages. The wiki's pages are few and long; on the website each of the long ones is an
area: a first page with a card for each of its parts, and a page for each part (scripts/build_site_docs.py). The words are
the wiki's, written once.

AREAS: by the wiki's page, its parts in turn. Each is the file it goes in (the same in every language, without .html) and
the English anchors of the wiki's headings that go on it, each with everything under it that no other part has. The part's
title is its first heading. A heading no part has stays on the area's first page, under the cards. A long area's parts are
in groups, each with its name in every language.

A heading named here that isn't on the wiki's page stops the build, so a heading renamed there is renamed here too.
"""
from __future__ import annotations


def group(en: str, ja: str, ko: str, pt: str) -> dict[str, str]:
    """A group's name, in each of the docs' languages."""
    return {"en": en, "ja": ja, "ko": ko, "pt-BR": pt}


AREAS: dict[str, list[tuple[dict[str, str] | None, list[tuple[str, list[str]]]]]] = {
    "Installing-Hoard": [(None, [
        ("install-on-windows", ["windows"]),
        ("install-on-a-mac", ["macos"]),
        ("install-on-linux", ["linux"]),
        ("updating-hoard", ["updating", "uninstalling"]),
        ("checking-a-download", ["checking-a-download"]),
        ("running-from-source", ["from-source-windows-macos-linux"]),
        ("moving-to-the-new-hoard", ["moving-to-the-new-hoard", "coming-from-hoard-1x"]),
    ])],
    "Getting-Started": [(None, [
        ("setup-assistant", ["the-setup-assistant-step-by-step"]),
        ("tour", ["the-tour"]),
        ("signing-in-by-hand", ["signing-in-without-your-saved-passwords"]),
        ("after-setup", ["after-setup"]),
    ])],
    "Stores": [(None, [
        ("stores-panel", ["the-stores-panel", "when-a-store-cant-be-reached"]),
        ("signing-in", ["signing-in", "signing-out"]),
        ("store-booth", ["booth"]),
        ("store-gumroad", ["gumroad"]),
        ("store-jinxxy", ["jinxxy"]),
        ("store-payhip", ["payhip"]),
        ("store-itch", ["itchio"]),
        ("saved-pages", ["importing-saved-pages"]),
    ])],
    "Library": [(None, [
        ("library-finding-things", ["finding-things"]),
        ("library-copies", ["copies-of-the-same-product"]),
        ("library-details", ["an-items-details"]),
        ("library-select-several", ["choosing-several-at-once"]),
        ("library-archive", ["archive-removed-and-hidden", "the-hidden-library"]),
        ("library-adults", ["products-for-adults"]),
        ("library-something-wrong", ["something-wrong-with-a-product"]),
        ("library-offline", ["offline"]),
    ])],
    "Downloads": [
        (group("Downloading", "ダウンロードする", "다운로드하기", "Baixar"), [
            ("downloading", ["downloading", "payhip", "itchio"]),
            ("downloads-which-files", ["which-files-to-save"]),
            ("downloads-tasks", ["one-thing-at-a-time-in-turn", "while-it-works"]),
            ("downloads-closing", ["closing-hoard-while-its-working", "resuming"]),
        ]),
        (group("Your files", "ファイル", "내 파일", "Seus arquivos"), [
            ("downloads-view", ["the-downloads-view"]),
            ("downloads-folder", ["your-downloads-folder"]),
            ("downloads-updates", ["updates-from-creators"]),
            ("downloads-checking", ["checking-your-downloads"]),
            ("downloads-disk-space", ["disk-space"]),
            ("downloads-editable-copy", ["changing-a-download-make-an-editable-copy"]),
        ]),
        (group("What's inside", "中身", "안에 든 것", "O que tem dentro"), [
            ("look-inside", ["look-inside"]),
            ("look-inside-code", ["code-in-it"]),
            ("look-inside-taking-files-out", ["taking-files-out"]),
            ("what-it-needs", ["what-it-needs"]),
        ]),
    ],
    "Sets": [
        (group("Making sets", "セットを作る", "세트 만들기", "Criar conjuntos"), [
            ("sets-tab", ["the-sets-tab"]),
            ("sets-making-one", ["making-a-set"]),
            ("sets-pictures", ["its-picture", "photos"]),
            ("mix-and-match", ["mix-and-match"]),
        ]),
        (group("Wishlists", "ほしい物リスト", "위시리스트", "Listas de desejos"), [
            ("wishlists", ["wishlists"]),
            ("wishlists-adding", ["adding-to-a-wishlist"]),
            ("wishlists-looking-through", ["looking-through-one"]),
        ]),
        (group("Sharing", "共有", "공유", "Compartilhar"), [
            ("sharing-a-set", ["sharing-a-set"]),
            ("sharing-short-links", ["short-links"]),
            ("sharing-from-the-website", ["making-a-set-on-the-website"]),
            ("hoard-links", ["hoard-links"]),
            ("sets-files", ["json-files", "where-sets-are-kept"]),
        ]),
    ],
    "Your-Own-Packages": [(None, [
        ("local-adding", ["adding-something"]),
        ("local-dropping", ["dropping-files-on-hoards-window", "dropping-a-folder", "a-folder-of-folders"]),
        ("local-sync-folder", ["the-local-sync-folder"]),
        ("local-changing", ["changing-it", "its-picture"]),
        ("local-folders", ["folders", "using-it"]),
        ("local-unity-package", ["make-a-unity-package"]),
        ("local-konoasset", ["from-konoasset"]),
        ("local-bbs-library-manager", ["from-bbs-library-manager"]),
    ])],
    "Projects": [
        (group("Your projects", "プロジェクト", "내 프로젝트", "Seus projetos"), [
            ("projects-list", ["the-list"]),
            ("projects-details", ["a-projects-details"]),
            ("projects-new", ["a-new-project"]),
            ("projects-git", ["source-control-git"]),
        ]),
        (group("Looking after one", "プロジェクトを管理する", "프로젝트 관리하기", "Cuidar de um projeto"), [
            ("projects-packages", ["managing-a-project"]),
            ("projects-products", ["what-you-put-in-it"]),
            ("projects-open-and-delete", ["open-it-back-it-up-or-delete-it"]),
            ("projects-unity-6", ["unity-6"]),
            ("projects-backups", ["backups"]),
            ("projects-logs", ["logs", "projects-tasks"]),
            ("projects-repositories", ["repositories", "unity-and-folders", "where-its-kept"]),
        ]),
    ],
    "Hoard-for-Unity": [(None, [
        ("unity-installing", ["installing", "what-it-needs"]),
        ("unity-in-your-project", ["whats-in-your-project"]),
        ("unity-importing", ["importing"]),
        ("unity-code-and-tools", ["code-in-a-package", "tools-the-project-has-already"]),
        ("unity-credits", ["credits"]),
        ("unity-projects-in-hoard", ["projects-in-hoard", "your-scene-on-its-tile"]),
        ("unity-safe", ["safe-by-design"]),
        ("unity-messages", ["if-the-window-says"]),
    ])],
    # (Hoard for Blender's area: its parts are the guide's, and its first page the wiki's page about it)
    "Hoard-for-Blender-Guide": [
        (group("Start here", "はじめに", "시작하기", "Comece aqui"), [
            ("blender-installing", ["installing-and-updating", "what-you-need"]),
            ("blender-finding-your-library", ["finding-your-library"]),
            ("blender-hoard-tab", ["the-hoard-tab", "the-chosen-product"]),
        ]),
        (group("Bringing things in", "読み込む", "가져오기", "Trazer coisas"), [
            ("blender-looking-inside", ["looking-inside-a-download"]),
            ("blender-models", ["importing-a-model", "several-models-at-once"]),
            ("blender-blend-files", ["blend-files", "images"]),
            ("blender-materials", ["unity-materials", "dragging-a-material-onto-a-part"]),
            ("blender-prefabs", ["prefabs"]),
            ("blender-big-avatars", ["big-prefabs", "avatars-with-a-lot-of-materials"]),
            ("blender-import-settings", ["import-settings"]),
        ]),
        (group("Avatars", "アバター", "아바타", "Avatares"), [
            ("blender-outfits", ["outfits-on-your-avatar"]),
            ("blender-toggles", ["toggles"]),
            ("blender-toggle-changes", ["what-toggles-and-sliders-change"]),
            ("blender-shape-keys", ["shape-keys"]),
            ("blender-constraints", ["constraints"]),
        ]),
        (group("Posing", "ポーズをつける", "포즈 잡기", "Fazer poses"), [
            ("blender-pose-controls", ["pose-controls"]),
            ("blender-arms-and-legs", ["arms-and-legs", "what-a-control-goes-with"]),
            ("blender-hands-and-feet", ["hands", "feet"]),
            ("blender-body", ["the-body"]),
            ("blender-eyes", ["eyes", "how-much-goes-along"]),
            ("blender-tails", ["tails"]),
            ("blender-keyframes", ["keyframes", "the-same-pose-on-the-other-side", "auto-ik"]),
            ("blender-about-the-controls", ["about-all-of-them"]),
        ]),
        (group("Effects and scenes", "エフェクトとシーン", "효과와 씬", "Efeitos e cenas"), [
            ("blender-particles", ["particles", "showing-and-hiding-them", "changing-one"]),
            ("blender-particles-as-unity-has-them", ["whats-as-unity-has-it", "theyre-black-in-a-cycles-render"]),
            ("blender-scenes", ["scenes"]),
            ("blender-lighting", ["baked-lighting"]),
        ]),
        (group("With Unity, and your files", "Unityとファイル", "Unity와 내 파일", "Com o Unity e os seus arquivos"), [
            ("blender-unity-projects", ["your-unity-projects"]),
            ("blender-send-to-unity", ["send-to-unity"]),
            ("blender-credits", ["in-this-file-and-your-credits"]),
            ("blender-asset-browser", ["the-asset-browser"]),
            ("blender-pictures", ["pictures-of-your-own-files"]),
        ]),
        (group("Settings and help", "設定とヘルプ", "설정과 도움말", "Configurações e ajuda"), [
            ("blender-preferences", ["the-add-ons-preferences", "where-it-keeps-things"]),
            ("blender-what-it-reads", ["what-it-reads-writes-and-runs"]),
            ("blender-import-message", ["what-the-import-message-means"]),
            ("blender-troubleshooting", ["troubleshooting"]),
            ("blender-faq", ["faq"]),
        ]),
    ],
    "Settings": [(None, [
        ("settings-folders", ["folders"]),
        ("settings-stores", ["stores"]),
        ("settings-downloading", ["how-hoard-downloads"]),
        ("settings-notifications", ["notifications"]),
        ("settings-look", ["look-and-feel"]),
        ("settings-your-own-themes", ["your-own-themes"]),
        ("settings-accessibility", ["accessibility"]),
        ("settings-features", ["features"]),
        ("settings-hoard-itself", ["hoard-itself", "help"]),
        ("settings-config-json", ["settings-only-in-configjson"]),
    ])],
    "Where-Hoard-Keeps-Things": [(None, [
        ("where-app-data", ["hoards-app-data-folder"]),
        ("where-pictures-and-projects", ["pictures", "your-unity-projects"]),
        ("where-logs", ["logs-and-reports", "what-hoard-is-doing-and-its-window", "copies-kept-when-something-went-wrong"]),
        ("where-downloads", ["your-downloads-folder", "the-creator-companions-folder"]),
        ("where-seals", ["seals", "support-reports"]),
        ("where-moving-computers", ["backing-up-and-moving-to-a-new-computer", "one-downloads-folder-two-computers"]),
        ("where-deleting-everything", ["deleting-everything"]),
    ])],
    "Troubleshooting": [(None, [
        ("problems-opening", ["opening-hoard"]),
        ("problems-signing-in", ["signing-in"]),
        ("problems-stores", ["stores"]),
        ("problems-downloads", ["downloads"]),
        ("problems-notifications", ["notifications", "the-hidden-library"]),
        ("reporting-a-problem", ["reporting-a-problem"]),
    ])],
    "Releasing": [(None, [
        ("releasing-hoard", ["hoard", "dependencies", "flathub"]),
        ("releasing-betas", ["betas", "kinds-of-release-and-latest"]),
        ("releasing-immutable", ["releases-are-immutable"]),
        ("releasing-signing", ["code-signing-windows", "virustotal", "updates-key"]),
        ("releasing-unity-and-blender", ["hoard-for-unity", "hoard-for-blender"]),
        ("releasing-website", ["the-website", "the-share-server", "the-wiki", "checks-on-every-change"]),
    ])],
}

# An area whose first page is another of the wiki's pages: {its parts' page: that page}. The parts' own page has the cards
# too, and isn't in the sidebar by itself.
FIRST_PAGE = {"Hoard-for-Blender-Guide": "Hoard-for-Blender"}

# A wiki page's own list of what's on it: on the website each part is a card.
NOT_ON_THE_SITE = {"on-this-page"}

# Headings that are gone from a page, by their old anchors, and the page that has what they said: an old link to one
# still leads somewhere useful.
MOVED: dict[str, dict[str, str]] = {
    "Hoard-for-Blender": {
        "seeing-whats-in-a-download": "blender-looking-inside",
        "your-unity-projects": "blender-unity-projects",
        "send-a-model-to-unity": "blender-send-to-unity",
        "keep-things-in-the-asset-browser": "blender-asset-browser",
        "pictures-of-your-own-files": "blender-pictures",
        "import-settings": "blender-import-settings",
        "prefabs": "blender-prefabs",
        "avatars-with-a-lot-of-materials": "blender-big-avatars",
        "toggles": "blender-toggles",
        "pose-controls": "blender-pose-controls",
        "particles": "blender-particles",
        "scenes": "blender-scenes",
        "if-the-panel-says": "blender-troubleshooting",
    },
    "Hoard-for-Blender-Guide": {f"whats-new-in-{v}": "Hoard-for-Blender-Updates" for v in (
        "0200", "0190", "0180", "0170", "0160", "0150", "0140", "0130", "0120", "0110", "0100", "090", "080")},
}
