# Adapted from K07VN/threadstudio, MIT. Offline subset with conservative token expansion.
import re
_VI_TEENCODE_MAP={'ko': 'không', 'khum': 'không', 'hok': 'không', 'đc': 'được', 'nnay': 'như này', 'ntn': 'như thế nào', 'trc': 'trước', 'mn': 'mọi người', 'mng': 'mọi người', 'mik': 'mình', 'bth': 'bình thường', 'thik': 'thích', 'lun': 'luôn', 'ngta': 'người ta', 'nyc': 'người yêu cũ', 'ae': 'anh em', 'cmt': 'bình luận', 'đhs': 'chẳng hiểu sao', 'okela': 'ok luôn', 'chx': 'chưa'}
_URL_RE = re.compile(r"https?://\S+|www\.\S+", re.IGNORECASE)
_EMOTICON_RE = re.compile(r"[:=;8][\-^']?[)DdpP(\[\]/\\|3]+|\)+|=\)+|:\(+|<3+")
_REPEAT_CHAR_RE = re.compile(r"([a-zA-Zà-ỹÀ-Ỹ])\1{2,}")
_MULTISPACE_RE = re.compile(r"\s+")


def normalize_teencode_offline(text: str, *, allow_emotion_tags: bool = False) -> str:
    """Deterministic Vietnamese teencode expansion (local subset)."""
    if not text:
        return ""
    cleaned = _URL_RE.sub("", text)
    if allow_emotion_tags and re.search(r"=?\){3,}|haha|hihi|kaka", cleaned, re.IGNORECASE):
        cleaned = _EMOTICON_RE.sub(" [cười] ", cleaned)
    else:
        cleaned = _EMOTICON_RE.sub(" ", cleaned)

    # Collapse elongated endings like "điiiii" -> "đi"
    cleaned = _REPEAT_CHAR_RE.sub(r"\1", cleaned)

    # Replace whole tokens preserving punctuation
    def _replace_word(match: re.Match[str]) -> str:
        word = match.group(0)
        low = word.lower()
        if low in _VI_TEENCODE_MAP:
            repl = _VI_TEENCODE_MAP[low]
            if word[0].isupper() and repl:
                return repl[0].upper() + repl[1:]
            return repl
        return word

    cleaned = re.sub(r"\b[a-zA-Z0-9à-ỹÀ-ỸđĐ%]+\b", _replace_word, cleaned)
    cleaned = re.sub(r"[^\w\s,.!?;:'\"“”\-()\[\]à-ỹÀ-ỸđĐ%]", " ", cleaned)
    cleaned = _MULTISPACE_RE.sub(" ", cleaned).strip()
    return cleaned


