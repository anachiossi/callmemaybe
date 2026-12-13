"""The tokenizer's byte table, apart so the show can use it without torch."""


def bytes_to_unicode() -> dict[int, str]:
    """Return the stand-in character of every byte (GPT-2 table)."""
    byte_to_unicode = {}
    n = 0
    for i in range(256):
        if 33 <= i <= 126 or 161 <= i <= 172 or 174 <= i <= 255:
            byte_to_unicode[i] = chr(i)
        else:
            # A counter, not the byte: byte 127 gets chr(289).
            byte_to_unicode[i] = chr(256 + n)
            n += 1
    return byte_to_unicode
