"""
Find the sections of a source text that extraction skips by default (#1575, #1570).

Product sheets and manuals carry text that yields junk when extracted: the
warranty, safety notices, legal small print, contact details, and copies of
the whole text in other languages. This module finds those sections with
simple, explainable heuristics, so the chunker can leave them out:

- **Sections.** The text splits into sections at page starts, at the source's
  headings, after blank lines, and at heading-like lines (a short line that
  is mostly upper case, or that names a boilerplate topic, such as "Limited
  Lifetime Warranty").
- **Language.** A section of at least ``MIN_LANGUAGE_WORDS`` words is in
  another language when the common short words (stopwords) of French, Spanish
  or German make up at least ``MIN_OTHER_SHARE`` of it and outnumber the
  English ones more than two to one. Prose has many stopwords; a multilingual
  parts list ("Screws / Vis / Tornillos") has few, so it is kept. The
  workspace's language is English: no setting names another.
- **English only.** The patterns are English, so the skip first checks that
  the whole source is English: English stopwords make up at least
  ``MIN_ENGLISH_SHARE`` of its words (English documents: 0.19-0.30; French,
  Spanish, German, Italian and Portuguese: under 0.03). A source with fewer
  than ``MIN_ENGLISH_LETTERS`` letters is too short to judge and counts as
  English. A source that isn't English has no section skipped, and its runs
  say so (``unsupported_language_note``) rather than pass it silently (#1791).
- **Boilerplate.** A section is boilerplate when at least ``MIN_HITS`` of its
  words are terms of one topic (warranty, safety, legal or contact) and they
  make up at least ``MIN_DENSITY`` of it, or ``HEADED_DENSITY`` when a heading
  names the topic; such a heading counts as ``HEADING_HITS`` terms. Contact
  terms are only strong signals: phone numbers, web and e-mail addresses.
- **Fragments** (at most ``MAX_FRAGMENT_WORDS`` words and no sentence, such
  as a page number or a label) are skipped only when the judged sections on
  both sides of them are skipped for the same reason, so a page number inside
  a skipped copy goes with it. Every other short section is kept.

Neighbouring sections skipped for the same reason are reported as one.
"""

from __future__ import annotations

import re
from collections.abc import Sequence
from dataclasses import dataclass

from domain.extraction.chunking import Heading, page_of, selected_spans

# The run input (and extract option) that turns skipping off when false
SKIP_INPUT = "skip_boilerplate"
NOTHING_LEFT = (
    "Everything on the selected pages looks like boilerplate or another language;"
    f" set {SKIP_INPUT} to false to extract it"
)

OTHER_LANGUAGE = "other_language"
WARRANTY = "warranty"
SAFETY = "safety"
LEGAL = "legal"
CONTACT = "contact"

# Fewer words than this are too few to judge a section's language by
MIN_LANGUAGE_WORDS = 6
# Another language's stopwords must outnumber the English ones by this factor
LANGUAGE_RATIO = 2
MIN_OTHER_STOPWORDS = 3
# ... and make up at least this share of the words (prose: 0.35-0.55; a
# trilingual parts list: about 0.15)
MIN_OTHER_SHARE = 0.3
# Boilerplate: at least this many terms of one topic, making up at least this
# share of the words (the lower share when a heading names the topic)
MIN_HITS = 3
MIN_DENSITY = 0.1
HEADED_DENSITY = 0.05
# A section this short, with no sentence in it, is a fragment (page number, label)
MAX_FRAGMENT_WORDS = 3
# A heading naming a boilerplate topic counts as this many of its terms
HEADING_HITS = 3
# A heading-like line is at most this long
MAX_HEADING_CHARS = 80
MAX_HEADING_WORDS = 10
PREVIEW_CHARS = 80
# A source with fewer letters than this is too short to judge its language by
MIN_ENGLISH_LETTERS = 200
# English stopwords make up at least this share of an English source's words
# (the benchmark documents: 0.19-0.30; a trilingual install sheet: 0.21; other
# languages: under 0.03). Words are runs of letters, so a text in a script
# written without spaces is a few long words with no English among them.
MIN_ENGLISH_SHARE = 0.05
# A text this long with fewer headings than this is one the skip can't see
# the sections of (a 133-page manual came in with none, #1680)
BLIND_MIN_CHARS = 20_000
BLIND_MAX_HEADINGS = 2

_WORD = re.compile(r"[^\W\d_]+")
_LINE = re.compile(r"[^\n]*\n?")
_SPACES = re.compile(r"\s+")
# A sentence ends in one of these; a numbered step starts with a number and a word
_SENTENCE_END = re.compile(r"[.!?:]\s*$|[.!?]\s")
_STEP = re.compile(r"^\W*(?:step\s*)?\d+[.)]?\s+[^\W\d_]", re.IGNORECASE)

# Common short words found only in that language (words shared with English,
# such as "a", "on", "in" and "an", are left out of every list)
_ENGLISH = frozenset(
    "the and with this that for your you are from not will into before after then these"
    " those have has be is it of to or by at as if all any which when should must can do"
    " does only other its their they them such than use".split()
)
_OTHER = frozenset(
    # French
    "le la les des du et est pour avec dans une sur pas que qui vous votre vos ou au aux"
    " ce cette ces ne par sont être été il elle nous leur sans peut tout tous toute de un"
    # Spanish
    " el los las del y es para con en por su sus se al usted este esta estos como más lo"
    " sin puede todos debe"
    # German
    " der die das und ist mit für nicht ein eine zu von sie auf den dem im sich werden"
    " wird oder bei auch nur".split()
)

# Terms of each boilerplate topic, counted in a section's lower-cased text
_TERMS: dict[str, re.Pattern[str]] = {
    WARRANTY: re.compile(
        r"\bwarrant\w*|\bguarantee\w*|\bpurchaser\w*|\bproof of purchase\b|\bmerchantab\w*"
        r"|\bconsequential\b|\bincidental\b|\bdefects?\b|\bliab(?:le|ility)\b|\bimplied\b"
        r"|\bexclusions?\b|\bremed(?:y|ies)\b|\bjurisdictions?\b|\bworkmanship\b"
        r"|\bfitness for a particular purpose\b|\blegal rights\b"
    ),
    SAFETY: re.compile(
        r"\bwarnings?\b|\bcaution\b|\bdanger\w*|\bhazard\w*|\binjur(?:y|ies)\b|\bdeath\b"
        r"|\bpacemakers?\b|\bmedical devices?\b|\bdefibrillators?\b|\bproposition 65\b"
        r"|\bp65warnings\b|\bcancer\b|\bbirth defects\b|\breproductive harm\b|\bchoking\b"
        r"|\bout of (?:the )?reach of children\b|\belectric shock\b"
    ),
    LEGAL: re.compile(
        r"©|\bcopyright\w*|\ball rights reserved\b|\btrademarks?\b|\bregistered\b"
        r"|\bpatents?\b|\bterms and conditions\b|\bprivacy\b"
    ),
    # Only strong signals: generic words such as "contact", "call" and "hours"
    # are ordinary instruction wording
    CONTACT: re.compile(
        r"\bcustomer service\b|[\w.+-]+@[\w-]+\.\w+|\b(?:www\.)?[\w-]+\.(?:com|ca|org|net)\b"
        r"|\b1[-. ]?8\d\d[-. ]?\w{3}[-. ]?\w{4}\b|\(\d{3}\)\s?\d{3}-\d{4}"
        r"|\b\d{3}[-.]\d{3}[-.]\d{4}\b"
    ),
}

# Headings that name a boilerplate topic (in English, French or Spanish)
_HEADINGS: dict[str, re.Pattern[str]] = {
    WARRANTY: re.compile(r"\bwarrant(?:y|ies)\b|\bgarantie\b|\bgarant[íi]a\b"),
    SAFETY: re.compile(
        r"^\W*(?:warnings?|caution|danger|important safety (?:information|instructions)"
        r"|safety (?:information|instructions|warnings?|notices?)|avertissement|advertencia"
        r"|precauci[óo]n|mise en garde)\W*$"
    ),
    LEGAL: re.compile(r"\bcopyright\b|\blegal notices?\b|\btrademarks?\b|\ball rights reserved\b"),
    CONTACT: re.compile(
        r"\bcustomer service\b|\bcontact us\b|\bservice (?:à la )?client\w*"
        r"|\bservicio al cliente\b|^\W*questions\W*$"
    ),
}


@dataclass(frozen=True)
class SkippedSection:
    """
    A span of the text extraction skips.

    Attributes:
        start: Offset of its first character in the whole text
        end: Offset just past its last character
        reason: other_language, warranty, safety, legal or contact
    """

    start: int
    end: int
    reason: str

    def to_json(self, text: str, page_starts: Sequence[int] = ()) -> dict[str, object]:
        """The section for a run's output: offsets, pages, reason and how it starts."""
        preview = _SPACES.sub(" ", text[self.start : self.end]).strip()
        if len(preview) > PREVIEW_CHARS:
            preview = preview[: PREVIEW_CHARS - 1].rstrip() + "…"
        return {
            "start": self.start,
            "end": self.end,
            "page_first": page_of(self.start, page_starts) if page_starts else None,
            "page_last": page_of(self.end - 1, page_starts) if page_starts else None,
            "reason": self.reason,
            "preview": preview,
        }


def skipped_sections(
    text: str,
    *,
    page_starts: Sequence[int] | None = None,
    headings: Sequence[Heading] | None = None,
    pages: str | None = None,
) -> list[SkippedSection]:
    """
    The sections of ``text`` extraction skips: other-language copies and
    warranty, safety, legal and contact sections, in text order.

    Args:
        text: The whole source text
        page_starts: Offset at which each page starts
        headings: Headings in the text
        pages: Page selection (see chunking.parse_page_range); only those
            pages are looked at. Needs ``page_starts``.

    Returns:
        The skipped sections, neighbours skipped for the same reason merged;
        none when the source isn't English (see unsupported_language_note)

    Raises:
        ValueError: ``pages`` is malformed or given without ``page_starts``
    """
    if not is_english(text):
        return []
    breaks = set(page_starts or []) | {h.start for h in headings or []}
    titles = {h.start: h.title for h in headings or []}
    skipped: list[SkippedSection] = []
    for span_start, span_end in selected_spans(text, page_starts or [], pages):
        sections = _sections(text, span_start, span_end, breaks)
        verdicts = _verdicts(
            [_judge(text[start:end], titles.get(start)) for start, end in sections]
        )
        for (start, end), reason in zip(sections, verdicts):
            if reason is None:
                continue
            last = skipped[-1] if skipped else None
            if (
                last is not None
                and last.reason == reason
                and last.end >= span_start
                and not text[last.end : start].strip()
            ):
                skipped[-1] = SkippedSection(last.start, end, reason)
            else:
                skipped.append(SkippedSection(start, end, reason))
    return skipped


def is_english(text: str) -> bool:
    """
    Whether the whole source reads as English, the only language the skip's
    patterns know: English stopwords make up at least ``MIN_ENGLISH_SHARE`` of
    its words. A text with fewer than ``MIN_ENGLISH_LETTERS`` letters is too
    short to judge and counts as English.
    """
    words = _WORD.findall(text.lower())
    if sum(len(word) for word in words) < MIN_ENGLISH_LETTERS:
        return True
    english = sum(1 for word in words if word in _ENGLISH)
    return english >= MIN_ENGLISH_SHARE * len(words)


def unsupported_language_note(text: str) -> str | None:
    """
    A run warning when the source isn't English, so the boilerplate skip,
    whose patterns are English only, skipped nothing in it; None otherwise.
    """
    if is_english(text):
        return None
    return (
        "The source doesn't look like English, and the boilerplate skip only supports English,"
        " so nothing in it was skipped: its warranty, safety, legal or contact text and copies"
        " in other languages may be extracted. Select its pages to leave them out"
    )


def _sections(text: str, start: int, end: int, breaks: set[int]) -> list[tuple[int, int]]:
    """
    Split text[start:end] into sections, trimmed of surrounding whitespace: a
    section starts at a page start or heading, after a blank line, or at a
    heading-like line.
    """
    sections: list[tuple[int, int]] = []
    section_start: int | None = None
    section_end = start
    after_blank = True
    position = start
    while position < end:
        match = _LINE.match(text, position, end)
        line_end = match.end() if match and match.end() > position else end
        line = text[position:line_end]
        stripped = line.strip()
        if not stripped:
            after_blank = True
        else:
            line_start = position + len(line) - len(line.lstrip())
            begins = (
                after_blank
                or any(position <= b <= line_start for b in breaks)
                or _heading_like(stripped)
            )
            if begins and section_start is not None:
                sections.append((section_start, section_end))
                section_start = None
            if section_start is None:
                section_start = line_start
            section_end = position + len(line.rstrip())
            after_blank = False
        position = line_end
    if section_start is not None:
        sections.append((section_start, section_end))
    return sections


def _heading_like(line: str) -> bool:
    """A short line that is mostly upper case or names a boilerplate topic."""
    if len(line) > MAX_HEADING_CHARS or line[-1] in ".,;":
        return False
    words = _WORD.findall(line)
    if not words or len(words) > MAX_HEADING_WORDS:
        return False
    letters = [c for c in line if c.isalpha()]
    upper = sum(1 for c in letters if c.isupper())
    if len(letters) >= 4 and upper >= 0.8 * len(letters):
        return True
    return _heading_topic(line) is not None


def _heading_topic(line: str) -> str | None:
    """The boilerplate topic a heading names, if any."""
    lowered = line.strip().lower()
    for topic, pattern in _HEADINGS.items():
        if pattern.search(lowered):
            return topic
    return None


def _first_line(section: str) -> str:
    return section.split("\n", 1)[0].strip()


def _judge(section: str, heading_title: str | None) -> str | None | bool:
    """
    A section's verdict: the reason it is skipped, None to keep it, or False
    when it is a fragment that goes with its neighbours.
    """
    lowered = section.lower()
    words = _WORD.findall(lowered)
    if len(words) >= MIN_LANGUAGE_WORDS:
        english = sum(1 for word in words if word in _ENGLISH)
        other = sum(1 for word in words if word in _OTHER)
        if (
            other >= MIN_OTHER_STOPWORDS
            and other >= MIN_OTHER_SHARE * len(words)
            and other > LANGUAGE_RATIO * english
        ):
            return OTHER_LANGUAGE

    hits = {topic: len(pattern.findall(lowered)) for topic, pattern in _TERMS.items()}
    first = _first_line(section)
    titles = [heading_title or "", first if _heading_like(first) else ""]
    headed = {topic for title in titles if title if (topic := _heading_topic(title)) is not None}
    for topic in headed:
        hits[topic] += HEADING_HITS
    for topic in sorted(hits, key=lambda topic: hits[topic], reverse=True):
        density = HEADED_DENSITY if topic in headed else MIN_DENSITY
        if hits[topic] >= MIN_HITS and hits[topic] >= density * len(words):
            return topic
    return False if _fragment(section, words) else None


def _fragment(section: str, words: list[str]) -> bool:
    """A page number or label: a few words, no sentence and no numbered step."""
    return (
        len(words) <= MAX_FRAGMENT_WORDS
        and not _SENTENCE_END.search(section)
        and not _STEP.match(section)
    )


def _verdicts(judged: list[str | None | bool]) -> list[str | None]:
    """
    Each section's verdict: a run of fragments is skipped only when the judged
    sections on both sides of it are skipped for the same reason (a run at
    either end needs only the one neighbour it has); otherwise it is kept.
    """
    verdicts: list[str | None] = []
    i = 0
    while i < len(judged):
        if judged[i] is not False:
            verdict = judged[i]
            verdicts.append(verdict if isinstance(verdict, str) else None)
            i += 1
            continue
        run_end = i
        while run_end < len(judged) and judged[run_end] is False:
            run_end += 1
        neighbours = {judged[j] for j in (i - 1, run_end) if 0 <= j < len(judged)}
        reason = neighbours.pop() if len(neighbours) == 1 else None
        verdicts.extend([reason if isinstance(reason, str) else None] * (run_end - i))
        i = run_end
    return verdicts


def skipped_by_reason(sections: Sequence[SkippedSection]) -> dict[str, int]:
    """How many sections were skipped for each reason, most first."""
    counts: dict[str, int] = {}
    for section in sections:
        counts[section.reason] = counts.get(section.reason, 0) + 1
    return dict(sorted(counts.items(), key=lambda kv: kv[1], reverse=True))


def skip_summary(
    sections: Sequence[SkippedSection], text: str, page_starts: Sequence[int] = ()
) -> dict[str, object]:
    """The keys a run's output gains: skipped_sections and skipped_sections_by_reason."""
    return {
        "skipped_sections": [section.to_json(text, page_starts) for section in sections],
        "skipped_sections_by_reason": skipped_by_reason(sections),
    }


def skip_note(sections: Sequence[SkippedSection]) -> str:
    """A run warning saying what was skipped and how to extract it anyway."""
    counts = ", ".join(f"{reason} {n}" for reason, n in skipped_by_reason(sections).items())
    noun = "section" if len(sections) == 1 else "sections"
    return (
        f"Skipped {len(sections)} {noun} as boilerplate or another language ({counts});"
        f" set {SKIP_INPUT} to false to extract them"
    )


def sections_unseen_note(text: str, heading_count: int) -> str | None:
    """
    A run warning when the text is long and has no or very few headings, so
    the skip splits it only at page starts, blank lines and heading-like lines
    and can miss other-language copies and boilerplate; None otherwise.
    """
    count = heading_count
    if len(text) < BLIND_MIN_CHARS or count > BLIND_MAX_HEADINGS:
        return None
    found = "no headings" if count == 0 else f"only {count} heading{'s' if count > 1 else ''}"
    return (
        f"The source has {found} detected, so the boilerplate skip could not see its sections;"
        " other-language copies and warranty, safety, legal or contact text may be extracted."
        " Check the text and select its pages to leave them out"
    )
