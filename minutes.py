"""Meeting minutes: read their text and work out which meeting they record.

Used by intake.py for files put in inbox/minutes/. A minutes file can be a
Word document (.docx), a PDF with text in it, or a text file. File names don't
matter: the board, date, and session come from the minutes' own heading, for
example

    City Council
    January 13, 2026
    Regular Session

The list of claims (every payment, vendor by vendor) that some minutes carry
at the end is left out: it crowds the search and names private residents
(deposit refunds, for example).

Future enrollment to add. communities - edit the settings below for its own minutes.
"""
import re
from datetime import datetime

import sources   # the department rules also name the boards

# ---- Settings (edit these for your community) ----------------------------------
# Where residents can find the minutes; answers link here
MINUTES_HOME = "https://northlibertyiowa.portal.civicclerk.com/"
# The words that start the body of the minutes, so the heading is what comes before
BODY_STARTS = re.compile(r"call to order", re.IGNORECASE)
# The first line of the claims list ("North Liberty Claims 01.13.2026"); the rest is left out
CLAIMS_START = re.compile(r"^.*\bclaims\s+\d{1,2}[./-]\d{1,2}[./-]\d{2,4}", re.IGNORECASE | re.MULTILINE)
HEADING_LENGTH = 400   # characters to look in when the body's start isn't found
TOO_LITTLE_TEXT = 200  # characters; less than this means a scan with no text in it

DATE = re.compile(r"(January|February|March|April|May|June|July|August|September|"
                  r"October|November|December)\s+(\d{1,2}),?\s+(\d{4})")
SESSION = re.compile(r"\b((?:regular|special|work|joint)\b[\w &]*?sessions?)\b", re.IGNORECASE)


def read_text(path):
    """The text of a Word document, PDF, or text file."""
    suffix = path.suffix.lower()
    if suffix == ".docx":
        # Every paragraph in the document, in order: including those inside
        # tables, text boxes, and content controls (Word's fill-in boxes, which
        # city templates use and the simpler document.paragraphs skips).
        import docx   # python-docx
        from docx.oxml.ns import qn
        from docx.text.paragraph import Paragraph
        document = docx.Document(path)
        fallback = "{http://schemas.openxmlformats.org/markup-compatibility/2006}Fallback"
        lines = [Paragraph(p, document).text
                 for p in document.element.body.iter(qn("w:p"))
                 if not any(a.tag == fallback for a in p.iterancestors())]   # skip duplicate copies
        return "\n".join(lines)
    if suffix == ".pdf":
        import pymupdf
        with pymupdf.open(path) as pdf:
            return "\n".join(page.get_text() for page in pdf)
    return path.read_text(encoding="utf-8", errors="replace")


def heading(text):
    """The part before the body of the minutes."""
    found = BODY_STARTS.search(text[:2000])
    return text[:found.start()] if found else text[:HEADING_LENGTH]

def has_body(text):
    """Whether the body of the minutes was read, not just the heading."""
    return bool(BODY_STARTS.search(text))

def meeting_details(text):
    """The board, date, and session from the heading, or None if it doesn't
    read like minutes (it needs both a board and a date)."""
    top = heading(text)
    board = sources.department_in(top)
    date = DATE.search(top)
    if not (board and date):
        return None
    month, day, year = date.groups()
    when = datetime.strptime(f"{month} {day} {year}", "%B %d %Y")
    session = SESSION.search(top)
    return {"board": board,
            "date": when,
            "session": " ".join(session.group(1).title().split()) if session else None}


def without_claims(text):
    """The minutes without the claims list at the end. Returns (text, whether it was cut)."""
    found = CLAIMS_START.search(text)
    return (text[:found.start()].rstrip() + "\n", True) if found else (text, False)


def title(details):
    """e.g. "City Council Minutes, January 13, 2026 (Regular Session)" """
    when = details["date"]
    words = f"{details['board']} Minutes, {when:%B} {when.day}, {when.year}"
    return f"{words} ({details['session']})" if details["session"] else words


def file_name(details):
    """e.g. "Minutes 2026-01-13 City Council Regular Session.txt": one name per
    meeting, so a second copy of the same minutes replaces the first."""
    parts = ["Minutes", f"{details['date']:%Y-%m-%d}", details["board"], details["session"] or ""]
    return " ".join(p for p in parts if p) + ".txt"
