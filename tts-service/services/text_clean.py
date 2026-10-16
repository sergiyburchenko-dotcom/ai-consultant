"""Strip markdown/formatting so TTS speaks words, not symbols.

LLM answers contain markdown (**bold**, # headers, [links](url), lists,
tables). Speech synthesizers spell out `*`, `#`, `()`, `[]` literally
("зірочка", "дужка"...). This cleaner keeps the words and drops the markup.
Display (chat) keeps the original markdown — cleaning applies to TTS only.
"""
import html
import re

_MD_LINK_RE = re.compile(r"!\[([^\]]*)\]\([^)]+\)|\[([^\]]+)\]\([^)]+\)")
_BARE_URL_RE = re.compile(r"https?://\S+|www\.\S+", re.IGNORECASE)
_EMOJI_RE = re.compile(
    "[\U0001F000-\U0001FAFF\u2600-\u27BF\u2B00-\u2BFF\uFE0F"
    "\u2190-\u21FF\u2300-\u23FF\u2700-\u27BF]"
)
_BOLD_RE = re.compile(r"(\*\*|__)(.+?)\1")
# word chars incl. Ukrainian letters for slash handling
_SLASH_RE = re.compile(r"(\w)/(\w)")


def clean_text_for_tts(text: str) -> str:
    """Return speakable plain text (empty string if nothing speakable)."""
    if not text:
        return ""

    t = html.unescape(text)
    # [text](url) -> text ; ![alt](src) -> alt
    t = _MD_LINK_RE.sub(lambda m: m.group(1) or m.group(2) or "", t)
    # bare URLs are unpronounceable
    t = _BARE_URL_RE.sub("", t)
    # structural line markers
    t = re.sub(r"^#{1,6}\s*", "", t, flags=re.MULTILINE)
    t = re.sub(r"^>\s?", "", t, flags=re.MULTILINE)
    t = re.sub(r"^\s*([-*+•]|\d+[.)])\s+", "", t, flags=re.MULTILINE)
    t = re.sub(r"^-{3,}\s*$", "", t, flags=re.MULTILINE)
    # inline markup -> inner words
    t = _BOLD_RE.sub(r"\2", t)
    # leftover formatting chars never carry spoken meaning
    t = re.sub(r"[*#_~`|]", " ", t)
    # unwrap brackets, keep content: (див. сайт) -> див. сайт
    t = re.sub(r"[(){}\[\]<>«»\"“”‘’]", " ", t)
    # бакалавр/магістр -> бакалавр, магістр (else "/" gets spelled out)
    t = _SLASH_RE.sub(r"\1, \2", t)
    # emoji / pictographs
    t = _EMOJI_RE.sub("", t)
    # collapse whitespace
    t = re.sub(r"[ \t]+", " ", t)
    t = re.sub(r"\n{3,}", "\n\n", t)
    return t.strip(" \n\t,;:")
