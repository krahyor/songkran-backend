import hashlib
import unicodedata


def search_vector(text):
    """Hash overlapping character pairs into a fixed-size vector, including Thai text."""
    text = unicodedata.normalize("NFC", text.casefold().strip())
    vector = [0.0] * 256
    for word in text.split():
        padded = f" {word} "
        for i in range(len(padded) - 1):
            pair = padded[i : i + 2].encode()
            bucket = hashlib.blake2s(pair, digest_size=1).digest()[0]
            vector[bucket] += 1
    return vector
