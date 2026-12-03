"""hoard/adult_words.py, the words that say a product is for adults (hoard/adult.py, issue #449), from the List of
Dirty, Naughty, Obscene, and Otherwise Bad Words (LDNOOBW, CC BY 4.0), kept as it was published in third_party/ldnoobw/.

    python3 scripts/build_adult_words.py           checks hoard/adult_words.py says what the lists and this file do
    python3 scripts/build_adult_words.py --write   writes it

LDNOOBW lists words to keep out of a stock-photo site's keywords: swearing, slurs and drugs as well as sex, and words
with everyday meanings in a product's name. Hoard marks a product for adults by them, and a product marked blurs its
pictures and makes a set with it in an Adult set, so not every entry is taken:

- English, Japanese, Korean and Chinese (the stores' own languages): every entry was read, and NOT_ADULT leaves out
  each one that doesn't say a product is for adults on its own: swearing and insults, slurs, drugs and violence, and
  words a VRChat product's name uses for something else (a size, a colour, clothing, a fashion, a body shape, an
  animal, a food, an everyday word). These are matched in names and tags: English as whole words, the other three
  anywhere in a name (they're written without spaces between words).
- The other languages: only as a tag, the whole of it, of 5 letters or more and not in EVERYDAY (words a tag or a
  name in another language uses for something else: a fan, a trio, a paw, a fish).

Changes from the published lists, as the license asks, are these choices; the lists themselves are unchanged.
"""
from __future__ import annotations

import sys
import unicodedata
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
LISTS = REPO / "third_party" / "ldnoobw"
OUT = REPO / "hoard" / "adult_words.py"
SOURCE = "https://github.com/LDNOOBW/List-of-Dirty-Naughty-Obscene-and-Otherwise-Bad-Words"
COMMIT = "5faf2ba42d7b1c0977169ec3611df25a3c08eb13"
REVIEWED = ("en", "ja", "ko", "zh")
JOINED_UP = ("ja", "ko", "zh")   # written without spaces between words: matched anywhere in a name

NOT_ADULT = {
    "en": {
        # swearing, insults, slurs, hate symbols, drugs and violence: not what a product is
        "apeshit", "arsehole", "ass", "asshole", "bastard", "bastardo", "bastinado", "beaner", "beaners", "bitch",
        "bitches", "bollocks", "bullshit", "bulldyke", "carpet muncher", "carpetmuncher", "cialis", "circlejerk",
        "clusterfuck", "coon", "coons", "darkie", "fag", "faggot", "fecal", "fuck", "fuckin", "fucking", "fucktards",
        "fudge packer", "fudgepacker", "god damn", "goodpoop", "honkey", "how to kill", "how to murder", "jigaboo",
        "jiggaboo", "jiggerboo", "kike", "mong", "motherfucker", "negro", "neonazi", "nig nog", "nigga", "nigger",
        "paki", "piece of shit", "pikey", "raghead", "shit", "shitblimp", "shitty", "slanteye", "spastic", "spic",
        "swastika", "tosser", "towelhead", "tranny", "twat", "viagra", "wetback", "white power", "🖕",
        # everyday words, sizes, colours, clothing, fashions, body shapes, animals, games and names in a product's
        "bareback", "big black", "bimbos", "blonde action", "blonde on blonde action", "blue waffle",
        "brunette action", "busty", "butt", "chocolate rosebuds", "cornhole", "dick", "dingleberries", "dingleberry",
        "dirty pillows", "domination", "escort", "eunuch", "fingering", "fuck buttons", "girl on", "goo girl",
        "hard core", "hardcore", "hooker", "horny", "hot carl", "hot chick", "huge fat", "jelly donut", "kinky",
        "leather straight jacket", "lolita", "nude", "octopussy", "panties", "panty", "playboy", "poof", "rectum",
        "scat", "sexuality", "sexy", "shota", "shrimping", "skeet", "snatch", "snowballing", "suck", "sucks",
        "sultry women", "swinger", "tainted love", "taste my", "tea bagging", "tied up", "tight white", "tit",
        "tongue in a", "tushy", "twink", "twinkie", "wrapping men", "xx",
    },
    "ja": {
        "3p", "s ＆ m", "sm", "xx", "アジアのかわいい女の子", "アスホール", "ゲイボーイ",
        "エッチ", "レイプ",   # (inside エッチング and ディスプレイプレート: as a tag, エッチ is adult.py's own) "いたずら", "エクスタシー", "エスコート", "オカマ", "おしっこ", "おしり",
        "オシリ", "お尻", "おっぱい", "オッパイ", "カント", "グロ", "コカイン", "しばり", "スウィンガー", "スラット",
        "スリット", "セクシーな", "ディック", "デブ", "なめ", "ニガー", "ヌード", "ネオ・ナチ", "ハードコア",
        "バック・スタイル", "パンティー", "ビッチ", "ファック", "ファンタジー", "フィスト", "フェティッシュ", "ぶっかけ",
        "フック", "プレイボーイ", "ベアバック", "ボーイズラブ", "ぽっちゃり", "ホモ", "ボンテージ", "マザー・ファッカー",
        "やおい", "ラティーナ", "ラバー", "ランジェリー", "レズビアン", "ローター", "ロリータ", "巨乳", "嫌い", "拷問",
        "殺し方", "殺人事件", "殺人方法", "支配", "自己愛性", "女の子", "女王様", "女子高生", "女装", "人種", "挿入",
        "脱衣", "直腸", "剃毛", "奴隷", "覗き", "縛り", "噴出", "糞", "糞便", "平手打ち", "変態", "毛深い", "誘惑", "裸",
        "両性", "両刀", "卍", "宦官",
    },
    "ko": {
        "개새끼", "개자식", "개좆", "개차반", "거유", "계집년", "고자", "노모", "니기미", "뒤질래", "또라이", "뙤놈", "로리타",
        "망가", "미친", "미친새끼", "변태", "병신", "보지", "쌍놈", "씨발", "씨발놈", "씨팔", "씹", "씹빨", "씹새끼", "씹알",
        "씹창", "씹팔", "암캐", "애자", "야사", "엄창", "염병", "옘병", "유모", "육갑", "자위", "자지", "잡년", "종간나",
        "좆", "좆만", "죽일년", "쥐좆", "짱깨", "쪽바리", "하드코어", "호로", "화냥년", "후레아들", "희쭈그리", "스와핑",
    },
    "zh": {
        "13.", "13点", "下三烂", "下贱", "个老子的", "九游", "交配", "仆街", "他奶奶", "他奶奶的", "他奶娘的", "他妈",
        "他妈ㄉ王八蛋", "他妈地", "他妈的", "他娘", "他马的", "你个傻比", "你他马的", "你全家", "你奶奶的", "你她马的", "你妈",
        "你妈的", "你娘", "你娘卡好", "你娘咧", "你它妈的", "你它马的", "你是鸡", "你是鸭", "你马的", "傻比", "傻逼", "册那",
        "刚度", "刚瘪三", "十三点", "卵子", "口肯", "吃屎", "后庭", "吹箫", "塞你公", "塞你娘", "塞你母", "塞你爸", "塞你老师",
        "塞你老母", "处女", "大卵子", "大卵泡", "奶奶的熊", "奸你", "她妈地", "她妈的", "她马的", "妈B", "妈个B", "妈个比",
        "妈个老比", "妈妈的", "妈比", "妈的", "妈的B", "妈逼", "妳她妈的", "妳妈的", "妳娘的", "妳老母的", "妳马的", "姘头",
        "姣西", "娘个比", "娘的", "婊子", "婊子养的", "它妈地", "它妈的", "射你", "小卵子", "小卵泡", "小瘪三", "小骚比",
        "小骚货", "屁眼", "屁股", "巨乳", "干x娘", "干七八", "干你", "干你妈", "干你娘", "干你老母", "干你良", "干妳妈",
        "干妳娘", "干妳老母", "干妳马", "干您娘", "干机掰", "干死CS", "干死GM", "干死你", "干死客服", "懆您妈", "懆您娘",
        "成人", "我操你祖宗十八代", "打飞机", "插你", "插死你", "撒尿", "操你", "操你全家", "操你奶奶", "操你妈", "操你娘",
        "操你祖宗", "操你老妈", "操你老母", "操妳", "操妳全家", "操妳妈", "操妳娘", "操妳祖宗", "操机掰", "操比", "操逼",
        "放荡", "日他娘", "日你", "日你妈", "日你老娘", "日你老母", "日批", "月经", "机机歪歪", "杂种", "激情", "灨你娘",
        "烂货", "烂逼", "狗屁", "狗日", "狗狼养的", "玉杵", "王八蛋", "瓜娃子", "瓜婆娘", "瓜批", "瘪三", "白烂", "白痴",
        "白癡", "祖宗", "私服", "笨蛋", "老二", "老味", "老母", "老瘪三", "老骚比", "老骚货", "肥西", "花柳", "贱B", "贱人",
        "贱货", "贼你妈", "赛你老母", "赛妳阿母", "赣您娘", "迷药", "逼样", "野鸡", "靠北", "靠母", "靠爸", "靠背", "靠腰",
        "驶你公", "驶你娘", "驶你母", "驶你爸", "驶你老师", "驶你老母", "骚比", "骚货", "骚逼", "鬼公", "鸡鸡", "龟儿子",
        "龟头", "卖比", "几八", "几叭", "几巴", "几芭", "懒教",   # (inside 乌龟头, 买卖比较, 几巴掌...)
        "咸家鏟", "冚家鏟", "咸家伶", "冚家拎", "笨實", "粉腸", "屎忽", "躝癱", "你老闆", "你老味", "你老母", "硬膠",
    },
}
# Words, in the other languages, that a tag uses for something else (in that language, or another).
EVERYDAY = {
    "anita", "asbak", "balen", "barom", "beurt", "bimbo", "bitte", "bonze", "burro", "comer", "corno", "debil", "folle",
    "franc", "gerbe", "gozar", "griet", "johny", "kanen", "lutka", "marha", "matje", "mufti", "nackt", "nicht", "orina",
    "palle", "panna", "pesce", "pinto", "pompa", "monta", "porca", "porco", "satan", "semen", "stake", "tanga", "vacca",
}


def entries(lang: str) -> list[str]:
    """A language's list, as published: one entry a line, blank lines left out."""
    return [line.strip() for line in (LISTS / lang).read_text("utf-8").splitlines() if line.strip()]


def languages() -> list[str]:
    """Every language LDNOOBW has a list for (its files' names)."""
    return sorted(p.name for p in LISTS.iterdir() if p.is_file() and p.name not in ("LICENSE", "README.md"))


def letters(word: str) -> int:
    """How many letters a word has (not spaces, digits or signs)."""
    return sum(unicodedata.category(c).startswith("L") for c in word)


def chosen() -> tuple[list[str], list[str], list[str]]:
    """(words matched as whole words in names and as tags, words matched anywhere in a name and as tags, words matched
    only as a tag), each NFKC, lower case, in order, once."""
    whole, joined, tags = [], [], []
    # (one left out in a language read through is left out of the others' too: "lolita" is in more lists than one)
    everyday = EVERYDAY | {unicodedata.normalize("NFKC", w).lower() for words in NOT_ADULT.values() for w in words}
    for lang in languages():
        skip = NOT_ADULT.get(lang, set())
        for entry in entries(lang):
            if entry in skip:
                continue
            word = unicodedata.normalize("NFKC", entry).lower()
            if lang in JOINED_UP:
                if letters(word) >= 2:   # (one character alone is in too many everyday words)
                    joined.append(word)
            elif lang in REVIEWED:
                if letters(word) >= 3:
                    whole.append(word)
            elif letters(word) >= 5 and word not in everyday:
                tags.append(word)
    seen: set[str] = set()
    keep = lambda words: [w for w in words if not (w in seen or seen.add(w))]  # noqa: E731
    return keep(whole), keep(joined), keep(tags)


def module() -> str:
    """hoard/adult_words.py's text."""
    whole, joined, tags = chosen()

    def listed(name: str, words: list[str], about: str) -> str:
        """One of the module's tuples, with a comment saying what it is."""
        body = "".join(f"    {w!r},\n" for w in words)
        return f"# {about}\n{name} = (\n{body})\n"
    return (f'"""The words that say a product is for adults (hoard/adult.py), from the List of Dirty, Naughty, Obscene, and\n'
            f"Otherwise Bad Words ({SOURCE}, commit {COMMIT[:12]}),\n"
            f"by Shutterstock and its contributors, CC BY 4.0 (hoard/ldnoobw-LICENSE.txt). Hoard takes some of its entries,\n"
            f'not all: scripts/build_adult_words.py, which writes this file, says which and why. Don\'t edit it by hand."""\n\n'
            f'SOURCE = "{SOURCE}"\nCOMMIT = "{COMMIT}"\n\n'
            + listed("WHOLE_WORDS", whole, "English: in a name as whole words, and as tags")
            + "\n" + listed("JOINED_UP", joined, "Japanese, Korean and Chinese: anywhere in a name, and as tags")
            + "\n" + listed("TAGS_ONLY", tags, "The other languages: only as a whole tag"))


def main(argv: list[str]) -> int:
    """Check hoard/adult_words.py, or write it (--write)."""
    text = module()
    if "--write" in argv:
        OUT.write_text(text, "utf-8")
        print(f"Wrote {OUT.relative_to(REPO)}")
        return 0
    if not OUT.is_file() or OUT.read_text("utf-8") != text:
        print("hoard/adult_words.py isn't what the lists and scripts/build_adult_words.py say. "
              "Run python3 scripts/build_adult_words.py --write.")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
