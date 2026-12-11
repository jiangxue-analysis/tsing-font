"""Explicit repertoire for the English-only Tsing release."""
EXTENDED_CODEPOINTS = (0x00A0, 0x00A5, 0x00A9, 0x00F7,
                      0x2013, 0x2014, 0x2018, 0x2019, 0x201C, 0x201D,
                      0x2026, 0x2212, 0x221E, 0x2248)
ENGLISH_CODEPOINTS = frozenset(range(0x20, 0x7F)) | frozenset(EXTENDED_CODEPOINTS)
