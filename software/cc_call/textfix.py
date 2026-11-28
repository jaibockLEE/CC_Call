"""Clean up recognizer text for display.

SenseVoice sometimes splits a Korean word before its particle or verb ending
("날씨 가", "걸리 셨 어요", "약 은"). Live (partial) text also ends with a
half-heard word and a premature period ("요즘 나.").
"""
import re

# Fragments that belong to the word before them. Kept to forms that are rarely
# separate words in speech, so real spaces are not removed.
ATTACH = {
    "가", "은", "는", "을", "를", "에", "의", "와", "과", "로", "으로", "에서", "에게",
    "께", "께서", "한테", "까지", "부터", "처럼", "보다", "이랑", "랑",
    "예요", "이에요", "셨", "셨어요", "셨어", "어요", "아요", "여요", "세요", "셔요", "습니다", "니다",
    "었어요", "았어요", "였어요", "겠어요", "죠", "지요", "네요", "군요",
}
_HANGUL = re.compile(r"[가-힣]")
_TRAIL_PUNCT = re.compile(r"[\s.,?!·…]+$")


_BRACKETS = re.compile(r"[\[(（【][^\])）】]*[\])）】]?")


def tidy(text: str) -> str:
    # Whisper invents bracketed captions on near-silence ("[렉스]", "(박수)")
    text = _BRACKETS.sub(" ", text)
    words = text.split()
    # and sometimes loops on one word ("다 다 다 다 ..."): keep one copy of a run of 3+
    runs = []
    for w in words:
        if runs and runs[-1][0] == w:
            runs[-1][1] += 1
        else:
            runs.append([w, 1])
    words = [w for w, n in runs for _ in range(1 if n >= 3 else n)]
    out = []
    for w in words:
        core = _TRAIL_PUNCT.sub("", w)
        if out and core in ATTACH and _HANGUL.search(out[-1][-1:] or ""):
            out[-1] += w
        else:
            out.append(w)
    return " ".join(out)


KEEP_SHORT = {"네", "예", "응", "어", "아니"}   # real one-word replies


def is_noise(text: str) -> bool:
    """A lone syllable like "너." or "아." from a breath or click."""
    core = re.sub(r"[^가-힣A-Za-z0-9]", "", text)
    return len(core) <= 1 and core not in KEEP_SHORT


def live_view(text: str) -> str:
    """Partial text for display: tidied, without the word still being spoken
    and without the period the model adds to an unfinished sentence."""
    text = _TRAIL_PUNCT.sub("", tidy(text))
    words = text.split()
    if len(words) >= 2:
        words = words[:-1]
    elif words and len(words[0]) <= 1:
        words = []        # a single syllable is almost always a guess
    return " ".join(words)
