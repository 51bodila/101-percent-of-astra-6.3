"""Word counting used by the wordstat command line tool."""
import re
from collections import Counter

WORD_RE = re.compile(r"[A-Za-z']+")


def tokenize(text):
    """Split text into words. Apostrophes inside a word are kept (it's)."""
    words = []
    for raw in WORD_RE.findall(text):
        word = raw.strip("'")
        if word:
            words.append(word)
    return words


def count_words(texts, ignore_case=False, min_length=1, exclude=()):
    """Count words across several texts.

    Words in `exclude` are skipped; that match is always case-insensitive.
    """
    excluded = {word.lower() for word in exclude}
    counts = Counter()
    for text in texts:
        for word in tokenize(text):
            if ignore_case:
                word = word.lower()
            if len(word) < min_length:
                continue
            if word.lower() in excluded:
                continue
            counts[word] += 1
    return counts


def top_words(counts, top=10):
    """The most common words, ties sorted alphabetically. top <= 0 means all."""
    rows = sorted(counts.items(), key=lambda item: (-item[1], item[0]))
    if top > 0:
        rows = rows[:top]
    return rows
