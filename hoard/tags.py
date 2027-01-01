"""Your tags, shared by the library and the downloads."""
from __future__ import annotations

from . import storage

import contextlib
import hashlib
import functools
import json
import os
import re
import threading
import time
import unicodedata
from pathlib import Path

from .paths import data_dir
from .safety import DataFileError, clean_text
from .storage import read_document as read_json_file, archive_document as set_aside, write_document as write_file_safely


# ----------------------------------------------------------------------------- tags
#
# Your own tags are shared by Hoard and Hoard, in tags.json in Hoard's app-data folder, so a
# product you tag in one shows the same tags in the other. Both tools know a product by its store and
# its name (tag_key), even though they number products differently.
#
# A tag can carry a word to match: every item whose name contains that word gets the tag, including
# items you buy later, unless you've removed it from that item. Keeping a suggested tag creates one.
# Suggested tags (words that turn up in several item names) are worked out fresh each time; hiding one
# stops it being suggested.

TAG_MAX_LENGTH = 40

# The kinds a tag could be given before issue #440 (as issue #157 listed them). Tags have none now: what a product is
# is its type (PRODUCT_TYPES), and a kind kept from before is carried over to its products' types (carry_kinds)
TAG_TYPES = ("avatar", "world", "clothing", "gimmick", "script", "texture", "other")
# What a product is (issue #223), a field of its own rather than a tag: every kind a tag can have, and a few more
PRODUCT_TYPES = ("avatar", "clothing", "accessory", "hair", "texture", "shader", "gimmick", "script", "tool",
                 "animation", "world", "other")
# Hoard's guess, from the words of a product's name and the tags its creator gave it on its store, the first that
# fits (so "Hoodie for Rusk avatar" is clothing, not an avatar). Words are matched whole in English and
# Portuguese; Japanese and Korean ones (no spaces between words), and Portuguese ones with an accent, anywhere in the name.
TYPE_WORDS = (
    ("shader", ("shader", "shaders", "poiyomi", "liltoon", "シェーダー", "셰이더")),
    ("animation", ("animation", "animations", "emote", "emotes", "dance", "pose", "poses", "mmd", "モーション", "ダンス", "ポーズ", "애니메이션",
                   "animação", "animações")),
    ("hair", ("hair", "hairs", "hairstyle", "wig", "ponytail", "髪", "ヘア", "髪型", "헤어", "cabelo", "cabelos",
              "penteado")),
    ("clothing", ("outfit", "outfits", "clothing", "clothes", "hoodie", "shirt", "t-shirt", "dress", "skirt", "pants",
                  "jacket", "coat", "sweater", "kimono", "uniform", "swimsuit", "bikini", "shoes", "boots", "socks",
                  "gloves", "lingerie", "costume", "衣装", "服", "コート", "パーカー", "ワンピース", "スカート", "의상", "옷",
                  "roupa", "roupas", "vestido", "saia", "camisa", "camiseta", "moletom", "casaco", "jaqueta", "calça", "biquíni",
                  "maiô", "sapatos", "tênis", "botas", "meias", "luvas")),
    ("accessory", ("accessory", "accessories", "ears", "tail", "tails", "horns", "wings", "glasses", "earrings",
                   "necklace", "choker", "ring", "piercing", "hat", "cap", "bag", "collar", "アクセサリー", "耳", "しっぽ",
                   "尻尾", "翼", "メガネ", "액세서리", "acessório", "orelhas", "cauda", "chifres", "asas", "óculos", "brincos", "colar",
                   "chapéu", "bolsa", "coleira")),
    ("texture", ("texture", "textures", "skin", "skins", "makeup", "tattoo", "decal", "テクスチャ", "スキン", "メイク", "텍스처",
                 "textura", "texturas", "maquiagem", "tatuagem")),
    ("gimmick", ("gimmick", "gimmicks", "prefab", "toggle", "system", "ギミック", "기믹")),
    ("tool", ("tool", "tools", "editor", "plugin", "addon", "add-on", "script", "scripts", "ツール", "툴", "ferramenta",
              "ferramentas")),
    ("world", ("world", "worlds", "map", "room", "ワールド", "월드", "mundo", "mundos", "mapa")),
    ("avatar", ("avatar", "avatars", "base", "model", "character", "characters", "アバター", "아바타")),
)


TAG_LIMITS = {"tags": 1000, "matching": 200, "per_item": 100, "tagged_items": 50000, "keys_per_change": 5000}

# Your note on a product (issue #304): what it's for, which avatar it's set up for, what you changed. Plain text, kept
# with your tags, so a refresh never clears it; never in a shared set.
NOTE_LENGTH, NOTE_LINES = 2000, 40


def clean_note(value) -> str:
    """A product's note as it's kept: its lines, each made safe as a name is (no control or invisible characters,
    single spaces), at most NOTE_LINES of them and NOTE_LENGTH characters in all."""
    if not isinstance(value, str):
        return ""
    lines = [clean_text(line, NOTE_LENGTH) for line in value.replace("\r\n", "\n").replace("\r", "\n").split("\n")]
    text = re.sub(r"\n{3,}", "\n\n", "\n".join(lines).strip())   # (a blank line between paragraphs, no more)
    return "\n".join(text.split("\n")[:NOTE_LINES])[:NOTE_LENGTH].strip()


# Characters a tag may contain besides letters, marks and digits (in any script, so Japanese works).
TAG_PUNCTUATION = " -_.+&'"


# Names that can confuse JavaScript programs reading tags.json into plain objects.
TAG_RESERVED = {"__proto__", "constructor", "prototype", "__defineGetter__", "__defineSetter__", "__lookupGetter__"}


TAG_KEY_RX = re.compile(r"^(booth|gumroad|jinxxy|payhip|itch|local):[^\W_]{1,300}\Z")   # local: your own (issue #80); \Z, as "$" lets a newline end it


_tag_lock = storage.metadata_lock


def tags_file() -> Path:
    """Where your tags are saved: tags.json in Hoard's folder in this user account's app data."""
    return data_dir() / "tags.json"


def legacy_tag_key(store: str, name: str) -> str:
    """How both tools identify a product for tagging: its store and its name, without versions or [labels]."""
    s = unicodedata.normalize("NFKC", name or "").lower()
    core = re.sub(r"【[^】]*】|\[[^\]]*\]|\([^)]*\)", " ", s)
    key = re.sub(r"[\W_]+", "", re.sub(r"\bv?\d+(?:\.\d+)*\b", " ", core))
    if len(key) < 4:
        key = re.sub(r"[\W_]+", "", s)
    if not key:  # a name made only of symbols
        key = "x" + hashlib.sha1(s.encode(), usedforsecurity=False).hexdigest()[:16]
    return f"{store.lower()}:{key[:300]}"


def tag_key(store: str, name: str, product_id=None) -> str:
    """Use a distinct known product key in SQLite; retain legacy keys for JSON."""
    legacy = legacy_tag_key(store, name)
    return storage.product_reference(store, name, product_id, legacy) if storage.enabled() else legacy


def key_resolver():
    """Resolve a list against one consistent identity snapshot, without per-item SQL."""
    if storage.enabled():
        return storage.database().reference_resolver()
    return lambda store, name, product_id=None: legacy_tag_key(store, name)


def clean_tag(value) -> str:
    """A tag as it's stored: lower case, letters, digits, spaces and - _ . + & ' only, at most 40 characters.

    Everything else, including invisible characters, commas, # and angle brackets, becomes a space, so
    tags are safe wherever they end up (the pages, the address bar, asset.json and other programs).
    """
    t = unicodedata.normalize("NFKC", value if isinstance(value, str) else "").lower()
    t = "".join(c if unicodedata.category(c)[0] in "LMN" or c in TAG_PUNCTUATION else " " for c in t)
    t = re.sub(r"\s+", " ", t).strip(TAG_PUNCTUATION)[:TAG_MAX_LENGTH].strip(TAG_PUNCTUATION)
    return "" if t in TAG_RESERVED else t


def name_text(name: str) -> str:
    """A name as tag matching reads it: joined-up CamelCase split, NFKC, lower case."""
    return unicodedata.normalize("NFKC", re.sub(r"(?<=[a-z])(?=[A-Z])", " ", name or "")).lower()


def _text_has_word(text: str, word: str) -> bool:
    """Whether a product's name contains a tag's word: a whole word (or its plural) in English, anywhere in other
    scripts."""
    if word.isascii():
        return re.search(rf"(?<![a-z0-9]){re.escape(word)}(?:s|es)?(?![a-z0-9])", text) is not None
    return word in text  # Japanese and other scripts don't separate words with spaces


def name_has_word(name: str, word: str) -> bool:
    """True when an item's name contains word on its own (plurals and joined-up CamelCase count)."""
    return _text_has_word(name_text(name), word)


_RUN = re.compile(r"[a-z0-9]+")


class TagMatcher:
    """Which matching tags a name has, found through its words instead of trying every tag on every name (review
    finding P-04). Gives exactly name_has_word's answers:

    - a word of only letters and digits matches when one of the name's words is it, or it plus "s" or "es": a
      lookup, with nothing more to check;
    - a phrase ("fox ears") can only match where the name has its first word ("fox") as a whole word: the index
      finds those names, and name_has_word's own test confirms each;
    - anything else (Japanese and other scripts, or a word starting with a symbol) is checked directly, which is a
      plain text search.
    """

    def __init__(self, tags: dict):
        self.first_word: dict[str, list] = {}   # a word's first letters-and-digits run -> [(tag, word, whole)]
        self.direct: list = []
        for tag, info in tags.items():
            word = (info or {}).get("match") if isinstance(info, dict) else None
            if not word:
                continue
            run = _RUN.match(word) if word.isascii() else None
            if run:
                self.first_word.setdefault(run.group(0), []).append((tag, word, run.end() == len(word)))
            else:
                self.direct.append((tag, word))

    def tags(self, name: str) -> set:
        """The tags whose words a product's name contains."""
        text = name_text(name)
        found = set()
        for run in set(_RUN.findall(text)):
            for tag, word, whole in self.first_word.get(run, ()):
                if whole or _text_has_word(text, word):   # a whole word equal to the run: matched outright
                    found.add(tag)
            for cut in (1, 2):   # the run is a whole matching word plus "s" or "es"
                if len(run) > cut and run.endswith(("s", "es")[cut - 1]):
                    for tag, word, whole in self.first_word.get(run[:-cut], ()):
                        if whole:
                            found.add(tag)
        for tag, word in self.direct:
            if _text_has_word(text, word):
                found.add(tag)
        return found


@contextlib.contextmanager
def _file_lock(path: Path, timeout: float = 10.0):
    """Hold an OS lock on path for the duration, so the two tools never save tags at the same moment."""
    path.parent.mkdir(parents=True, exist_ok=True)
    fh = open(path, "a+")
    deadline = time.time() + timeout
    try:
        while True:
            try:
                if os.name == "nt":
                    import msvcrt
                    fh.seek(0)
                    msvcrt.locking(fh.fileno(), msvcrt.LK_NBLCK, 1)
                else:
                    import fcntl
                    fcntl.flock(fh.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
                break
            except OSError:
                if time.time() > deadline:
                    raise TimeoutError("The other Hoard tool is saving tags right now. Try again in a moment.")
                time.sleep(0.05)
        yield
    finally:
        if os.name == "nt":
            try:
                import msvcrt
                fh.seek(0)
                msvcrt.locking(fh.fileno(), msvcrt.LK_UNLCK, 1)
            except OSError:
                pass
        fh.close()


class TagStore:
    """Your tags. Every change re-reads tags.json under a lock, so both tools can edit them safely.

    tags.json holds:
      tags      {name: {"match": word or null}}  every tag you have, even ones on no items yet (one kept from before
                                                   issue #440 may have a "type", one of TAG_TYPES, until carry_kinds)
      items     {tag_key: [tag, ...]}              tags you put on items
      excluded  {tag_key: [tag, ...]}              matched tags you took off an item
      hidden    [word, ...]                        suggestions you hid
      types     {tag_key: product type}            what a product is, as you set it (issue #223)
      notes     {tag_key: text}                    your note on a product (issue #304)
    """

    def __init__(self, path: Path | None = None):
        """Use tags.json in Hoard's app-data folder, or another file (for tests)."""
        self.path = path or tags_file()

    @staticmethod
    def empty() -> dict:
        """A tag file with nothing in it."""
        return {"version": 1, "tags": {}, "items": {}, "excluded": {}, "hidden": [], "types": {}, "notes": {}}

    @staticmethod
    def sanitize(raw) -> dict:
        """Keep only well-formed content from a tags file: clean names, valid product keys, within the limits."""
        data = TagStore.empty()
        if not isinstance(raw, dict):
            return data
        tags = raw.get("tags") if isinstance(raw.get("tags"), dict) else {}
        matching, renamed = 0, {}
        for name, info in list(tags.items())[:TAG_LIMITS["tags"]]:
            # a name older versions allowed but the rules no longer do is converted, not lost ("fox/dog" -> "fox dog")
            new = clean_tag(name) if isinstance(name, str) else ""
            if not new:
                continue
            renamed[name] = new
            match = info.get("match") if isinstance(info, dict) else None
            match = clean_tag(match) if isinstance(match, str) else ""
            if match and matching >= TAG_LIMITS["matching"]:
                match = ""
            kind = info.get("type") if isinstance(info, dict) and info.get("type") in TAG_TYPES else None
            if new in data["tags"]:  # two old names became one: keep the first's match unless it had none
                match = data["tags"][new]["match"] or match
                matching -= bool(data["tags"][new]["match"])
                kind = data["tags"][new].get("type") or kind
            matching += bool(match)
            data["tags"][new] = {"match": match or None, **({"type": kind} if kind else {})}
        for field in ("items", "excluded"):
            mapping = raw.get(field) if isinstance(raw.get(field), dict) else {}
            for key, names in list(mapping.items())[:TAG_LIMITS["tagged_items"]]:
                if isinstance(key, str) and TAG_KEY_RX.match(key) and isinstance(names, list):
                    keep = sorted({renamed[t] for t in names[:TAG_LIMITS["per_item"]] if isinstance(t, str) and t in renamed})
                    if keep:
                        data[field][key] = keep
        hidden = raw.get("hidden") if isinstance(raw.get("hidden"), list) else []
        data["hidden"] = sorted({w for w in hidden[:TAG_LIMITS["tags"]] if isinstance(w, str) and w and clean_tag(w) == w})
        types = raw.get("types") if isinstance(raw.get("types"), dict) else {}   # a product's type, as you set it (#223)
        data["types"] = {k: v for k, v in list(types.items())[:TAG_LIMITS["tagged_items"]]
                         if isinstance(k, str) and TAG_KEY_RX.match(k) and v in PRODUCT_TYPES}
        notes = raw.get("notes") if isinstance(raw.get("notes"), dict) else {}   # your notes (issue #304)
        for k, v in list(notes.items())[:TAG_LIMITS["tagged_items"]]:
            note = clean_note(v) if isinstance(k, str) and TAG_KEY_RX.match(k) else ""
            if note:
                data["notes"][k] = note
        return data

    def load(self) -> dict:
        """The saved tags, checked, or an empty set when there's no file yet or it can't be read."""
        try:
            return self.sanitize(read_json_file(self.path, 16 * 1024 * 1024))
        except (OSError, DataFileError):
            return self.empty()

    def _save(self, data: dict) -> None:
        """Write tags.json safely; on Linux and macOS only you can read it."""
        write_file_safely(self.path, json.dumps(data, indent=1, ensure_ascii=False, sort_keys=True))
        if os.name == "posix":
            storage.private(self.path)
            os.chmod(self.path.parent, 0o700)

    @staticmethod
    def tags_for(data: dict, key: str, name: str, matcher: "TagMatcher | None" = None) -> list[str]:
        """The tags an item has: the ones you gave it, plus matching ones, minus any you took off it. For a list of
        items, pass one TagMatcher(data["tags"]) to every call."""
        mine = {t for t in data["items"].get(key, []) if t in data["tags"]}
        auto = (matcher or TagMatcher(data["tags"])).tags(name)
        return sorted((mine | auto) - set(data["excluded"].get(key, [])))

    def change(self, body: dict) -> None:
        """Apply one change from the page. Raises ValueError with a readable message when it doesn't make sense."""
        if not isinstance(body, dict):
            raise ValueError("Unknown tag change.")
        action = body.get("action")
        with _tag_lock, _file_lock(self.path.with_suffix(".lock")):
            data = self.empty()
            if storage.exists(self.path):
                try:
                    data = self.sanitize(read_json_file(self.path, 16 * 1024 * 1024))
                except DataFileError:
                    set_aside(self.path)  # keep the damaged file rather than overwrite it
            self._apply(data, action, body)
            self._save(data)

    def rekey(self, old: str, new: str, keep: bool = False) -> bool:
        """A product renamed in Hoard (a Local product, issue #416): its tags, the ones taken off it, its kind and its
        note follow it to its new name. What the new name has already stays, and is added to. keep: the old name keeps
        them too (another product has it). Returns whether it had any."""
        if old == new or not TAG_KEY_RX.match(old) or not TAG_KEY_RX.match(new):
            return False
        with _tag_lock, _file_lock(self.path.with_suffix(".lock")):
            if not storage.exists(self.path):
                return False
            try:
                data = self.sanitize(read_json_file(self.path, 16 * 1024 * 1024))
            except DataFileError:
                return False   # (a damaged file is left for change to set aside)
            changed = False
            for field in ("items", "excluded"):
                if old in data[field]:
                    data[field][new] = sorted(set(data[field].get(new, [])) | set(data[field][old]))
                    if not keep:
                        del data[field][old]
                    changed = True
            for field in ("types", "notes"):
                if old in data[field]:
                    data[field].setdefault(new, data[field][old])
                    if not keep:
                        del data[field][old]
                    changed = True
            if changed:
                self._save(data)
            return changed

    def carry_kinds(self, products: dict[str, str]) -> int:
        """Issue #440: tags have no kinds now. Each kind you gave a tag before becomes the type of the products that
        have the tag (given it, or matched by its word), where you hadn't set one, as their type was taken from it;
        then the tags' kinds go, so nothing you set is lost. products: {tag key: name} of the products Hoard lists
        (a tag's word matches their names); one you tagged that isn't listed is carried over too. Returns how many
        products were given a type."""
        with _tag_lock, _file_lock(self.path.with_suffix(".lock")):
            if not storage.exists(self.path):
                return 0
            try:
                data = self.sanitize(read_json_file(self.path, 16 * 1024 * 1024))
            except DataFileError:
                return 0   # (a damaged file is left for change to set aside)
            if not any(info.get("type") for info in data["tags"].values()):
                return 0
            matcher, given = TagMatcher(data["tags"]), 0
            for key in {**dict.fromkeys(data["items"], ""), **products}:
                if key in data["types"] or len(data["types"]) >= TAG_LIMITS["tagged_items"]:
                    continue
                kinds = {(data["tags"].get(t) or {}).get("type") for t in self.tags_for(data, key, products.get(key, ""), matcher)}
                # (in the types' own order, as the Library took it: one tagged both Avatar and Clothing is an avatar)
                kind = next((k for k in PRODUCT_TYPES if k in kinds and k != "other"), None)
                if kind:
                    data["types"][key] = kind
                    given += 1
            for info in data["tags"].values():
                info.pop("type", None)
            self._save(data)
            return given

    def change_all(self, bodies: list[dict]) -> list[str]:
        """Several changes, read and saved once (bringing in another tool's library: hoard/konoasset.py). One that
        doesn't make sense is left out, not the rest: returns why each left out wasn't made."""
        problems = []
        with _tag_lock, _file_lock(self.path.with_suffix(".lock")):
            data = self.empty()
            if storage.exists(self.path):
                try:
                    data = self.sanitize(read_json_file(self.path, 16 * 1024 * 1024))
                except DataFileError:
                    set_aside(self.path)
            for body in bodies:
                trial = json.loads(json.dumps(data))   # (a change that fails partway leaves nothing behind)
                try:
                    self._apply(trial, body.get("action") if isinstance(body, dict) else None, body if isinstance(body, dict) else {})
                except ValueError as e:
                    problems.append(str(e))
                    continue
                data = trial
            self._save(data)
        return problems

    @staticmethod
    def _apply(data: dict, action, body: dict) -> None:
        """Make one change to the loaded tags. See change() for the actions."""
        tags, items, excluded = data["tags"], data["items"], data["excluded"]
        name = clean_tag(body.get("name"))

        def need(value, what="a tag name"):
            """The value, or ValueError asking for it when it's empty."""
            if not value:
                raise ValueError(f"Give {what}.")
            return value

        def drop(mapping, key, tag):
            """Take a tag off one entry in a mapping, removing the entry once it has none."""
            left = [t for t in mapping.get(key, []) if t != tag]
            if left:
                mapping[key] = left
            else:
                mapping.pop(key, None)

        if action == "assign":
            given = body.get("keys") if isinstance(body.get("keys"), list) else []
            if len(given) > TAG_LIMITS["keys_per_change"]:
                raise ValueError(f"Tag up to {TAG_LIMITS['keys_per_change']} products at a time.")
            keys = [k for k in given if isinstance(k, str) and TAG_KEY_RX.match(k)]
            add = [t for t in (clean_tag(v) for v in (body.get("add") or [])[:20]) if t]
            remove = [t for t in (clean_tag(v) for v in (body.get("remove") or [])[:20]) if t]
            if not keys or not (add or remove):
                raise ValueError("Choose products and a tag.")
            if len(set(tags) | set(add)) > TAG_LIMITS["tags"]:
                raise ValueError(f"That's more than {TAG_LIMITS['tags']} tags. Delete some first.")
            if len(set(items) | set(keys)) > TAG_LIMITS["tagged_items"] and add:
                raise ValueError("That's more tagged products than Hoard can keep.")
            for t in add:
                tags.setdefault(t, {"match": None})
            for key in keys:
                for t in add:
                    items[key] = sorted(set(items.get(key, [])) | {t})
                    drop(excluded, key, t)
                if len(items.get(key, [])) > TAG_LIMITS["per_item"]:
                    raise ValueError(f"A product can have up to {TAG_LIMITS['per_item']} tags.")
                for t in remove:
                    drop(items, key, t)
                    if (tags.get(t) or {}).get("match"):  # keep a matching tag off this item from now on
                        excluded[key] = sorted(set(excluded.get(key, [])) | {t})
        elif action == "create":
            tags.setdefault(need(name), {"match": None})
            if len(tags) > TAG_LIMITS["tags"]:
                raise ValueError(f"That's more than {TAG_LIMITS['tags']} tags. Delete some first.")
        elif action == "keep":  # a suggestion becomes your tag, matched by its word
            need(name)
            if len(set(tags) | {name}) > TAG_LIMITS["tags"]:
                raise ValueError(f"That's more than {TAG_LIMITS['tags']} tags. Delete some first.")
            tags[name] = {**tags.get(name, {}), "match": name}
            data["hidden"] = [w for w in data["hidden"] if w != name]
        elif action == "match":
            if need(name) not in tags:
                raise ValueError(f"There's no tag called {name}.")
            tags[name] = {**tags[name], "match": clean_tag(body.get("match")) or None}
        elif action == "set-type":   # what these products are (issue #223), or "" for Hoard's guess again
            given = body.get("keys") if isinstance(body.get("keys"), list) else []
            keys = [k for k in given[:TAG_LIMITS["keys_per_change"]] if isinstance(k, str) and TAG_KEY_RX.match(k)]
            kind = body.get("type") or ""
            if not keys or kind not in (*PRODUCT_TYPES, ""):
                raise ValueError("Choose products and a type Hoard knows.")
            for key in keys:
                if kind:
                    data["types"][key] = kind
                else:
                    data["types"].pop(key, None)
            if len(data["types"]) > TAG_LIMITS["tagged_items"]:
                raise ValueError("That's more products with a type than Hoard can keep.")
        elif action == "note":   # your note on these products (a product and its copies: issue #304), or "" for none
            given = body.get("keys") if isinstance(body.get("keys"), list) else []
            keys = [k for k in given[:TAG_LIMITS["keys_per_change"]] if isinstance(k, str) and TAG_KEY_RX.match(k)]
            if not keys or not isinstance(body.get("note"), str):
                raise ValueError("Choose a product, and write its note.")
            if len(body["note"]) > NOTE_LENGTH * 2:
                raise ValueError(f"A note can be at most {NOTE_LENGTH} characters.")
            note = clean_note(body["note"])
            for key in keys:
                if note:
                    data["notes"][key] = note
                else:
                    data["notes"].pop(key, None)
            if len(data["notes"]) > TAG_LIMITS["tagged_items"]:
                raise ValueError("That's more products with a note than Hoard can keep.")
        elif action == "rename":
            new = need(clean_tag(body.get("to")), "a new name")
            if need(name) not in tags:
                raise ValueError(f"There's no tag called {name}.")
            if new != name:
                old_info = tags.pop(name)
                tags.setdefault(new, old_info)  # renaming onto an existing tag merges the two
                if not (tags[new] or {}).get("match") and (old_info or {}).get("match"):
                    tags[new] = old_info
                for mapping in (items, excluded):
                    for key in list(mapping):
                        if name in mapping[key]:
                            mapping[key] = sorted((set(mapping[key]) - {name}) | {new})
        elif action == "delete":
            tags.pop(need(name), None)
            for mapping in (items, excluded):
                for key in list(mapping):
                    drop(mapping, key, name)
        elif action == "hide":
            if need(name) not in data["hidden"]:
                data["hidden"] = sorted(data["hidden"] + [name])
        elif action == "unhide":
            data["hidden"] = [w for w in data["hidden"] if w != need(name)]
        else:
            raise ValueError("Unknown tag change.")
        if sum(1 for info in tags.values() if (info or {}).get("match")) > TAG_LIMITS["matching"]:
            raise ValueError(f"Only {TAG_LIMITS['matching']} tags can match names. Turn off matching on some first.")
        if len(data["hidden"]) > TAG_LIMITS["tags"]:
            raise ValueError("That's too many hidden suggestions.")


def _any_word(words) -> re.Pattern:
    """Finds any of a type's words in a name or tag: whole, for words in plain Latin letters; anywhere, for Japanese,
    Korean and those with an accent."""
    whole = [re.escape(w.lower()) for w in words if w.isascii()]
    return re.compile("|".join([rf"(?<![a-z0-9])(?:{'|'.join(whole)})(?![a-z0-9])"] * bool(whole)
                               + [re.escape(w) for w in words if not w.isascii()]))


_TYPE_RX = tuple((kind, _any_word(words)) for kind, words in TYPE_WORDS)


def guess_type(name: str, store_tags=()) -> str | None:
    """Hoard's guess at what a product is (PRODUCT_TYPES), from its name and its store's tags, or None."""
    return _guessed(" ".join([unicodedata.normalize("NFKC", name or "").lower(),
                              *[t for t in store_tags or () if isinstance(t, str)]]))


@functools.lru_cache(maxsize=1 << 16)   # (every product's, each time a page asks for them: the same every time)
def _guessed(text: str) -> str | None:
    """guess_type's answer for a name and its tags, joined."""
    for kind, words in _TYPE_RX:
        if words.search(text):
            return kind
    return None


def product_type(data: dict, key: str, name: str, mine=(), store_tags=()) -> tuple[str | None, str | None]:
    """What a product is, and how Hoard knows: ("clothing", "yours") as you set it (or as a tag's kind said, before
    issue #440: carried over); or Hoard's guess ("guess"). (None, None) when nothing says. mine: its tags (unused
    since tags have no kinds; kept for callers)."""
    if data.get("types", {}).get(key) in PRODUCT_TYPES:
        return data["types"][key], "yours"
    kind = guess_type(name, store_tags)
    return (kind, "guess") if kind else (None, None)


def tag_overview(data: dict, entries: list[dict]) -> dict:
    """What the page's tag manager shows: every tag with its item count and match word, suggestions, hidden words."""
    counts: dict[str, int] = {}
    sugg: dict[str, int] = {}
    for e in entries:
        for t in e["tags"]:
            counts[t] = counts.get(t, 0) + 1
        for t in e["suggested"]:
            sugg[t] = sugg.get(t, 0) + 1
    return {
        "file": str(tags_file()),
        "tags": sorted(({"name": t, "match": (info or {}).get("match"), "count": counts.get(t, 0)}
                        for t, info in data["tags"].items()), key=lambda x: (-x["count"], x["name"])),
        "suggestions": sorted(({"name": t, "count": n} for t, n in sugg.items()), key=lambda x: (-x["count"], x["name"])),
        "hidden": sorted(data["hidden"]),
    }
