def word_count(text):
    return len(text.split())


def capitalize_words(text):
    return " ".join(word[0].upper() + word[1:] for word in text.split())


def is_palindrome(text):
    cleaned = "".join(ch.lower() for ch in text if ch.isalnum())
    return cleaned == cleaned[::-1]


def most_common_word(text):
    if not text.strip():
        return None
    counts = {}
    for word in text.lower().split():
        counts[word] = counts.get(word, 0) + 1
    return max(counts, key=counts.get)


def truncate(text, limit):
    if len(text) <= limit:
        return text
    return text[: limit - 3] + "..."
