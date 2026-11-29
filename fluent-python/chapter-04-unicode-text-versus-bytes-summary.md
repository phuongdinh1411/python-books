# Chapter 4 – Unicode Text Versus Bytes

## Core Idea
**1 character ≠ 1 byte.** Python 3 enforces a hard separation between human-readable text (`str`) and raw binary data (`bytes`/`bytearray`). Understanding encoding and decoding is mandatory for any program that processes text from files, networks, or databases.

## The Character Problem
- A **code point** is a number assigned to a character: `U+0041` → `'A'`
- An **encoding** maps code points to bytes: UTF-8, UTF-16, Latin-1, etc.
- **Encoding** converts `str → bytes`; **decoding** converts `bytes → str`

```python
s = 'café'
b = s.encode('utf8')   # b'caf\xc3\xa9'  — 5 bytes, 4 chars
b.decode('utf8')       # 'café'
```

## Binary Sequence Types
| Type | Mutable? | Use |
|---|---|---|
| `bytes` | No | Immutable binary data |
| `bytearray` | Yes | Mutable binary buffer |
| `memoryview` | — | Zero-copy view over bytes-like object |

Each element of `bytes`/`bytearray` is an integer 0–255. Slices return the same type; single indexing returns `int`.

## Common Encodings
| Codec | Key facts |
|---|---|
| `utf-8` | Variable 1–4 bytes; ASCII-compatible; most common on the web |
| `utf-16` | 2–4 bytes; BOM used to signal byte order |
| `latin-1` / `iso8859-1` | Single byte; Western European |
| `cp1252` | Legacy Western European Windows codec; differs from Latin-1 in bytes 0x80–0x9F |
| `ascii` | 7-bit; 128 code points only |

## Handling Encode/Decode Errors
```python
# Encoding errors
'São Paulo'.encode('ascii')             # UnicodeEncodeError
'São Paulo'.encode('ascii', errors='ignore')   # b'So Paulo'
'São Paulo'.encode('ascii', errors='replace')  # b'S?o Paulo'
'São Paulo'.encode('ascii', errors='xmlcharrefreplace')  # b'S&#227;o Paulo'

# Decoding errors
b'\x80abc'.decode('utf-8', errors='replace')   # '\ufffdabc' (replacement character)
b'\x80abc'.decode('utf-8', errors='ignore')    # 'abc'
```
Python 3 source files default to UTF-8. An encoding cookie on the first or second line can declare another codec; a shebang alone does not declare source encoding.

## Detecting Encoding
There is **no reliable algorithmic way** to detect encoding from bytes alone. The `chardet` library heuristically detects encodings for common formats. **Byte Order Marks (BOM)** (`\xff\xfe` for UTF-16-LE) provide a hint but are not universal.

## The Unicode Sandwich
Best practice for programs handling text:

```
Bytes in → decode as early as possible
                ↓
    Work only with str internally
                ↓
Encode to bytes as late as possible → Bytes out
```

Always specify `encoding=` when opening text files:
```python
open('data.txt', encoding='utf-8')  # explicit; portable
open('data.txt')                    # version/configuration-dependent default
```

## Unicode Normalisation
The same visual character can have multiple representations:
- `'café'` — `c`, `a`, `f`, `é` (1 code point)
- `'café'` — `c`, `a`, `f`, `e`, `◌́` (combining accent, 2 code points)

```python
import unicodedata
s1 = 'café'
s2 = 'cafe\u0301'
s1 == s2   # False — different code points
unicodedata.normalize('NFC', s1) == unicodedata.normalize('NFC', s2)  # True
```

**Normal forms:**
- `NFC` — canonical decomposition followed by composition where possible; commonly used for text storage
- `NFD` — decompose; split into base + combining marks
- `NFKC` / `NFKD` — also fold compatibility characters (e.g. `ﬁ` → `fi`)

For case-insensitive matching use `str.casefold()` (more thorough than `.lower()`).

## Sorting Unicode Text
```python
import locale
locale.setlocale(locale.LC_ALL, 'pt_BR.UTF-8')
sorted(fruits, key=locale.strxfrm)   # locale-aware sort

# Or use PyICU / icu.Collator for portable Unicode-correct sorting
```

## `str` vs `bytes` in APIs
- `re` patterns: compile with `str` patterns for text; `bytes` patterns for binary
- `os` functions: accept both; pass `bytes` only when handling non-decodable filenames
- `os.fsencode()` / `os.fsdecode()` — bridge between `str` paths and filesystem bytes

## Code points are not display characters

`len(text)` counts code points, not user-perceived characters (grapheme clusters). Combining accents and joined emoji can occupy several code points. Slicing by code-point indexes may split a visible character. UTF-8 byte offsets are a different coordinate system again.

Choose normalization according to the domain. NFC preserves canonical equivalence; NFKC also merges compatibility distinctions such as full-width letters. That can help search but lose information in original documents. Case folding does not solve look-alike characters from different scripts or all identifier-security problems.

Replacement and ignore error handlers lose data. Use strict decoding when corrupt input must be rejected. Latin-1 decoding always succeeds for arbitrary bytes, so success alone is no evidence that the encoding is correct.

## The Unicode database and dual-mode behavior

`unicodedata` exposes the metadata behind many string operations. `name(char, default)` retrieves an official character name; `category(char)` identifies its general category; `numeric(char)` retrieves a human numeric value rather than the code-point number returned by `ord`.

The book's `cf.py` character finder uppercases query words, splits each character name into words, and uses a subset check to require every query word. Searching a limited code-point range makes the behavior easy to test. This becomes an inverted-index search service in Chapter 21.

Numeric predicates are different contracts: `'²'.isdigit()` is true but `'²'.isdecimal()` is false; `'½'.isnumeric()` is true, and `unicodedata.numeric('½')` is `0.5`. Unicode text regex `\d` matches decimal digits, not every numeric character. Bytes regex `\d` and `\w` use ASCII classifications; `re.ASCII` requests that restriction for text patterns too.

Removing combining marks after NFD decomposition is a lossy search transformation, not a Unicode normalization form. It can alter meaning, including in non-Latin scripts. Keep originals and choose which scripts, if any, should lose diacritics.

For sorting, the book demonstrates `pyuca.Collator.sort_key` using the Unicode Collation Algorithm and discusses PyICU for language-specific collation. Default UCA order is not every locale's order; `locale.setlocale` also changes process-wide state. A UTF-8 BOM can be consumed with `utf-8-sig`; explicit `utf-16-le` differs from BOM-aware `utf-16`.

### Focused example: search character names and inspect numeric meaning

This reduced character finder follows the book's word-subset search mechanism. Restricting the range keeps the example fast; a full finder can inspect all supported code points.

```python
import re
import unicodedata as ud

def find_by_name(query, start=32, stop=128):
    wanted = set(query.upper().split())
    for codepoint in range(start, stop):
        char = chr(codepoint)
        name = ud.name(char, '')
        if name and wanted <= set(name.split()):
            yield char, name

assert ('A', 'LATIN CAPITAL LETTER A') in list(find_by_name('capital latin a'))
assert ud.category('A') == 'Lu'
assert ud.numeric('½') == 0.5
assert '²'.isdigit() and not '²'.isdecimal()
assert '½'.isnumeric() and not '½'.isdigit()
assert re.fullmatch(r'\d', '٣') is not None
assert re.fullmatch(r'\d', '٣', flags=re.ASCII) is None
assert re.fullmatch(rb'\d', '٣'.encode('utf-8')) is None
```

Name-based search is insensitive to word order and requires every query word. It is not fuzzy matching or translation. The Unicode database distinguishes code-point identity, general category, and numeric meaning; using one as a substitute for another silently changes a text-processing contract.

Source: pp. 129–130, 144–157, especially “The Unicode Database,” pp. 150–155. Version supplement: UTF-8 mode and Python 3.15's UTF-8 default change older locale-default assumptions; explicit encodings still document the format. See [PEP 686](https://peps.python.org/pep-0686/).

## Worked example (standalone)

```python
import unicodedata

def search_key(text):
    return unicodedata.normalize('NFC',
        unicodedata.normalize('NFC', text).casefold())

composed = 'café'
decomposed = 'cafe\u0301'
assert composed != decomposed
assert search_key(composed) == search_key(decomposed)
assert search_key('Straße') == search_key('STRASSE')
assert len(decomposed) == 5
assert len(composed.encode('utf-8')) == 5
assert len(composed) == 4
assert b'\x80'.decode('utf-8', errors='replace') == '\ufffd'
```

Keep the original text for display; store a separate comparison key when normalization is appropriate. Specify an encoding at file boundaries, ideally with a `with open(..., encoding='utf-8')` block.

## Practice and self-check

1. Predict: why do `len('é')` and `len('é'.encode('utf-8'))` differ?
2. Implement: normalize a list of names into search keys while preserving their original spelling.
3. Decide: would `errors='ignore'` be acceptable when importing account identifiers?

<details>
<summary>Answer cues</summary>

1. One code point requires two UTF-8 bytes.
2. Keep `(original, search_key(original))` pairs. Define a collision policy if distinct inputs get the same key.
3. Usually no: silently dropping bytes can change identities. Reject or explicitly quarantine bad records.

</details>

Related: [dictionary keys](chapter-03-dictionaries-and-sets-summary.md). Reference: [Unicode HOWTO](https://docs.python.org/3/howto/unicode.html).

## Closing Thoughts
Every program that touches text outside pure ASCII must understand encoding. The three most common mistakes are: not specifying encoding when opening files, assuming UTF-8 is always safe, and neglecting Unicode normalisation before comparing strings. The Unicode sandwich pattern prevents most encoding bugs by confining bytes to the I/O boundary.
