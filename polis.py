"""Pol.is: turn a conversation's public results into a document the assistant
can search, with real vote counts for every statement.

    python polis.py                 # download the latest results and file them
    python polis.py --from <folder> # use CSV files saved in a folder instead

Then run python build_index.py.

It writes two files from the same counts:
  data/public_input/Polis - <topic>.md   for the chat's search (a section per statement)
  prepared/polis/<report id>.json        the exact numbers, for reports to read directly
                                         (outside data/, so it isn't indexed twice)

Pol.is publishes each report's results as CSV files (no login needed). This
reads three of them:
  summary.csv            the topic and description
  comments.csv           each statement, and whether a moderator approved it
  participant-votes.csv  one anonymous row per participant: their opinion
                         group, then their vote on each statement
                         (agree 1, disagree -1, pass 0, blank = didn't vote)
and checks its counts against a fourth, comment-groups.csv (Pol.is's own totals).

The vote totals are counted here, from participant-votes.csv, so that test
accounts can be left out. Like Pol.is's own report, it counts only participants
Pol.is has placed in an opinion group; someone who has voted only a few times
has no group yet (a blank group-id) and is counted once they do. Only approved statements are included: the
assistant's index is public, and a statement nobody has reviewed could say
anything. Opinion groups smaller than MIN_GROUP_SIZE aren't reported on their
own, so no one's votes can be picked out.

Other communities edit the settings below for their own conversation (s).
"""
import csv
import io
import json
import sys
from datetime import date
from pathlib import Path

import requests

# ---- Settings (edit these for your community) ----------------------------------
REPORT_ID = "r64prchmmc9wbfhjw4tic"
LEAVE_OUT = {"0"}        # participant numbers to leave out (0 = the library's staff test account)
DEPARTMENT = "Community input"
MIN_GROUP_SIZE = 3       # smaller opinion groups are counted in the totals but not shown on their own
MIN_VOTES = 5            # fewer votes than this: "too few votes to say yet"
MAJORITY = 0.6           # "broad agreement" means at least this share of votes agreed

EXPORT = f"https://pol.is/api/v3/reportExport/{REPORT_ID}/"
REPORT_PAGE = f"https://pol.is/report/{REPORT_ID}"
COLLECTION = Path("data") / "public_input"
PREPARED = Path("prepared") / "polis"
CHANNEL = "Pol.is (anonymous online voting)"   # how residents gave this input; reports name it
CATALOG = Path("sources.json")
HEADERS = {"User-Agent": "MordecAI (North Liberty Library assistant)"}
GROUP_LETTERS = "ABCDEFGHIJ"   # Pol.is shows group 0 as A, 1 as B, and so on
AS_OF = "Results as of"        # the line with the date; ignored when checking for changes


# ---- Reading the results ---------------------------------------------------------
def read_csv(name, folder):
    """One of the report's CSV files, as text: from Pol.is, or from a saved folder."""
    if folder:
        return (Path(folder) / name).read_text(encoding="utf-8")
    r = requests.get(EXPORT + name, headers=HEADERS, timeout=30)
    r.raise_for_status()
    return r.content.decode("utf-8")


def rows(text):
    return list(csv.reader(io.StringIO(text)))


def read_results(folder=None):
    summary = {row[0]: row[1] for row in rows(read_csv("summary.csv", folder)) if len(row) > 1}
    comments = list(csv.DictReader(io.StringIO(read_csv("comments.csv", folder))))
    approved = {c["comment-id"]: c["comment-body"].strip()
                for c in comments if c["moderated"] == "1"}
    everyone = list(csv.DictReader(io.StringIO(read_csv("participant-votes.csv", folder))))
    polis_totals = list(csv.DictReader(io.StringIO(read_csv("comment-groups.csv", folder))))
    return summary, approved, everyone, polis_totals


# ---- Counting --------------------------------------------------------------------
def tally(voters, statement_id):
    """Agree, disagree, and pass counts for one statement among these voters."""
    votes = [v.get(statement_id, "") for v in voters]
    return {"agree": votes.count("1"), "disagree": votes.count("-1"), "pass": votes.count("0")}


def voted(counts):
    return counts["agree"] + counts["disagree"] + counts["pass"]


def share(part, whole):
    return f"{round(100 * part / whole)}%" if whole else "0%"


def where_people_stand(total, groups):
    """A plain label for a statement. groups: the counts of each reported group."""
    n = voted(total)
    if n < MIN_VOTES:
        return "Too few votes to say yet"
    leaning = [("agree" if g["agree"] > g["disagree"] else
                "disagree" if g["disagree"] > g["agree"] else "split") for g in groups]
    if "agree" in leaning and "disagree" in leaning:
        return "Divides the opinion groups"
    if total["agree"] >= MAJORITY * n and "disagree" not in leaning:
        return "Broad agreement"
    if total["disagree"] >= MAJORITY * n and "agree" not in leaning:
        return "Broad disagreement"
    if total["pass"] >= 0.5 * n:
        return "Many unsure (most passed)"
    if total["agree"] > total["disagree"] and "disagree" not in leaning:
        return "Leans toward agreeing"
    if total["disagree"] > total["agree"] and "agree" not in leaning:
        return "Leans toward disagreeing"
    return "Mixed"


def people(n):
    return f"{n} person" if n == 1 else f"{n} people"


def describe_counts(counts):
    n = voted(counts)
    return (f"{counts['agree']} agreed ({share(counts['agree'], n)}), "
            f"{counts['disagree']} disagreed ({share(counts['disagree'], n)}), "
            f"{counts['pass']} passed ({share(counts['pass'], n)})")


def check_against_polis(approved, voters, left_out_voters, polis_totals):
    """Our totals plus the left-out participants' votes should equal Pol.is's own
    totals. Returns a list of statements that don't match (empty when all is well)."""
    problems = []
    for row in polis_totals:
        sid = row["comment-id"]
        if sid not in approved:
            continue
        ours = tally(voters + left_out_voters, sid)
        theirs = {"agree": int(row["total-agrees"]), "disagree": int(row["total-disagrees"]),
                  "pass": int(row["total-passes"])}
        if ours != theirs:
            problems.append(f"statement {sid}: counted {ours}, Pol.is says {theirs}")
    return problems


# ---- The counts, once ---------------------------------------------------------------
def analyze(summary, approved, voters, not_yet_counted=0):
    """Everything both files need: the conversation, its opinion groups, and each
    approved statement's counts and label."""
    by_group = {}
    for v in voters:
        by_group.setdefault(v["group-id"], []).append(v)
    shown = {g: members for g, members in sorted(by_group.items(), key=lambda kv: int(kv[0]))
             if len(members) >= MIN_GROUP_SIZE}
    statements = []
    for sid, text in sorted(approved.items(), key=lambda item: int(item[0])):
        total = tally(voters, sid)
        groups = {GROUP_LETTERS[int(g)]: tally(members, sid) for g, members in shown.items()}
        voted_groups = {letter: c for letter, c in groups.items() if voted(c)}
        statements.append({"id": int(sid), "text": text,
                           "label": where_people_stand(total, list(voted_groups.values())),
                           "votes": {**total, "voted": voted(total)},
                           "groups": {letter: {**c, "voted": voted(c)}
                                      for letter, c in voted_groups.items()}})
    return {"channel": CHANNEL,
            "topic": summary.get("topic", "Pol.is conversation"),
            "description": summary.get("conversation-description", "").strip(),
            "source": REPORT_PAGE,
            "participants": len(voters),
            "groups": {GROUP_LETTERS[int(g)]: len(m) for g, m in shown.items()},
            "people_in_small_groups": sum(len(m) for g, m in by_group.items() if g not in shown),
            "not_yet_counted": not_yet_counted,
            "statements": statements}


# ---- The document for the chat's search ----------------------------------------------
def markdown(results, as_of):
    def listed(label):
        found = [f"- {s['text']} (statement {s['id']})"
                 for s in results["statements"] if s["label"] == label]
        return found or ["- None so far."]

    def some(label, note=""):
        return [f"{line}{note}" for line in listed(label) if "None" not in line]

    hidden = results["people_in_small_groups"]
    group_sizes = ", ".join(f"Group {letter}: {people(n)}" for letter, n in results["groups"].items())
    lines = [
        f"# Pol.is conversation: {results['topic']}",
        "",
        f"{AS_OF} {as_of}. Source: {results['source']}",
        "",
        "## About this conversation",
        "",
        results["description"],
        "",
        f"Participants who voted: {results['participants']}. Statements: "
        f"{len(results['statements'])} approved by a moderator. Pol.is sorted participants into "
        f"opinion groups by how they voted ({group_sizes}"
        + (f"; {people(hidden)} in smaller groups counted in the totals only" if hidden else "")
                + "). "
        + (f"{people(results['not_yet_counted'])} who voted only a few times "
           f"{'is' if results['not_yet_counted'] == 1 else 'are'} not counted yet, as in Pol.is's "
           f"own report. " if results["not_yet_counted"] else "")
        + "These are the people who chose to take part, not a random sample of residents, "
        "and with this few, one vote can move a percentage a lot.",
        "",
        "## Where people agree", "", *listed("Broad agreement"), "",
        "## Where people disagree", "", *listed("Broad disagreement"), "",
        "## Where the opinion groups split", "", *listed("Divides the opinion groups"), "",
        "## Leaning one way", "",
        *some("Leans toward agreeing", " (leans toward agreeing)"),
        *some("Leans toward disagreeing", " (leans toward disagreeing)"), "",
        "## Mixed or unsure", "", *listed("Mixed"), *some("Many unsure (most passed)"), "",
    ]
    for s in results["statements"]:
        lines += [f"## Statement {s['id']}: {s['text']}", "",
                  f"Where people stand: {s['label']}.",
                  f"Votes: {s['votes']['voted']} of {results['participants']} participants voted. "
                  f"{describe_counts(s['votes'])}."]
        for letter, counts in s["groups"].items():
            lines.append(f"Group {letter} ({counts['voted']} voted): {describe_counts(counts)}.")
        lines.append("")
    return "\n".join(lines)


def without_date(text):
    return "\n".join(line for line in text.splitlines() if not line.startswith(AS_OF))


def main():
    folder = sys.argv[sys.argv.index("--from") + 1] if "--from" in sys.argv else None
    summary, approved, everyone, polis_totals = read_results(folder)
    grouped = [v for v in everyone if v["group-id"].strip()]   # as Pol.is counts them
    voters = [v for v in grouped if v["participant"] not in LEAVE_OUT]
    left_out_voters = [v for v in grouped if v["participant"] in LEAVE_OUT]
    not_yet_counted = sum(1 for v in everyone
                          if not v["group-id"].strip() and v["participant"] not in LEAVE_OUT)
    problems = check_against_polis(approved, voters, left_out_voters, polis_totals)

    results = analyze(summary, approved, voters, not_yet_counted)
    as_of = f"{date.today():%B} {date.today().day}, {date.today().year}"
    topic = results["topic"]

    # The document for search; rewritten only when the results change, so the date
    # (and the index) moves only then
    name = f"Polis - {topic}.md"
    target = COLLECTION / name
    text = markdown(results, as_of)
    changed = not target.exists() or without_date(target.read_text(encoding="utf-8")) != without_date(text)
    if changed:
        COLLECTION.mkdir(parents=True, exist_ok=True)
        target.write_text(text, encoding="utf-8")

    # The numbers for reports, saved alongside whenever the document changes
    numbers = PREPARED / f"{REPORT_ID}.json"
    if changed or not numbers.exists():
        PREPARED.mkdir(parents=True, exist_ok=True)
        numbers.write_text(json.dumps({"as_of": as_of, **results}, indent=2) + "\n", encoding="utf-8")

    catalog = json.loads(CATALOG.read_text(encoding="utf-8")) if CATALOG.exists() else {}
    catalog.setdefault(name, {}).update({"title": f"Pol.is conversation: {topic}",
                                         "url": REPORT_PAGE, "via": "polis",
                                         "department": DEPARTMENT})
    CATALOG.write_text(json.dumps(catalog, indent=2) + "\n", encoding="utf-8")

    print(f"{target.as_posix()}: {'updated' if changed else 'unchanged'} "
        f"({len(approved)} approved statements, {len(voters)} participants"
          + (f", {not_yet_counted} not counted yet" if not_yet_counted else "") + ")")
    print(f"{numbers.as_posix()}: the numbers for reports")
    if problems:
        print("Please check: our counts don't match Pol.is's for")
        for p in problems:
            print("  " + p)
    else:
        print("Counts match Pol.is's own totals (after leaving out the test account).")
    print("Next: run python build_index.py, then commit and push.")


if __name__ == "__main__":
    main()
