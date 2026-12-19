"""The READMEs (English, Japanese, Korean and Brazilian Portuguese), as a newcomer meets them: what Hoard is, how to
install it and how to use it come first; the Jinxxy notice, backups, the star chart and the legal parts follow, all
still there; and each README links every other language."""
from __future__ import annotations

import re
import unittest
from pathlib import Path

from tests.isolation import IsolatedTestCase

REPO = Path(__file__).resolve().parent.parent
READMES = {
    "README.md": {"install": "## Install (Windows)", "use": "## Using Hoard", "unity": "## Hoard in Unity",
                  "jinxxy": "## Jinxxy: what changed", "backups": "## Backups", "liability": "### No liability",
                  "star": "## Star History", "legal": "## Legal"},
    "README.ja.md": {"install": "## インストール(Windows)", "use": "## Hoardの使い方", "unity": "## UnityでHoardを使う",
                     "jinxxy": "## Jinxxy: 変更点", "backups": "## バックアップ", "liability": "<a id=\"no-liability\">",
                     "legal": "## 法的情報"},
    "README.ko.md": {"install": "## 설치 (Windows)", "use": "## Hoard 사용법", "unity": "## Unity에서 Hoard 쓰기",
                     "jinxxy": "## Jinxxy: 바뀐 점", "backups": "## 백업", "liability": "<a id=\"no-liability\">",
                     "legal": "## 법적 정보"},
    "README.pt-BR.md": {"install": "## Instalação (Windows)", "use": "## Como usar o Hoard", "unity": "## Hoard no Unity",
                        "jinxxy": "## Jinxxy: o que mudou", "backups": "## Backups",
                        "liability": "### Nenhuma responsabilidade", "star": "## Histórico de estrelas",
                        "legal": "## Informações legais"},
}


class TheReadmes(IsolatedTestCase):

    def test_what_a_newcomer_needs_comes_first(self):
        for name, at in READMES.items():
            with self.subTest(name):
                text = (REPO / name).read_text("utf-8")
                where = {k: text.index(v) for k, v in at.items()}   # (each one is still there)
                callout = text.index("> [!IMPORTANT]")
                for later in ("jinxxy", "backups", "liability") + (("star",) if "star" in at else ()):
                    self.assertLess(where["unity"], where[later], f"install and first steps before {later}")
                self.assertLess(where["install"], where["use"])
                self.assertLess(where["use"], where["unity"])
                self.assertLess(where["install"], callout, "the Jinxxy notice is for people who already use Hoard")
                self.assertLess(where["jinxxy"], callout, "and stays at the top of its section")
                self.assertLess(callout, where["backups"])
                if "star" in at:
                    self.assertLess(where["star"], where["legal"], "the star chart near the end")
                toc = re.search(r"^## 📖.*?\n---", text, re.M | re.S).group(0)
                anchors = re.findall(r"\]\(#([^)]+)\)", toc)
                self.assertLess(anchors.index("backups"), anchors.index(next(a for a in anchors if "keep" in a
                                                                            or "protege" in a)),
                                "the table of contents in the same order")
                self.assertEqual(anchors[0], next(a for a in anchors if "install" in a or "instala" in a),
                                 "it starts with installing")

    def test_each_readme_links_every_other_language(self):
        for name in READMES:
            with self.subTest(name):
                bar = next(line for line in (REPO / name).read_text("utf-8").splitlines()
                           if "README" in line and "·" in line)
                for other in READMES:
                    if other != name:
                        self.assertIn(f'href="{other}"', bar)


if __name__ == "__main__":
    unittest.main()
