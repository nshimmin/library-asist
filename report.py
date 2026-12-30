"""Report mode (first version): a full report on a policy question for
community leaders, from what residents said and what the record shows.

    python report.py "Should the city use an AI chatbot to answer residents' questions?"
    python report.py --evidence "..."   # how the queries and what the report would be built from
    python report.py --save "..."       # also save the report in reports/ (not committed)
    python report.py --check "..."      # add a second pass that checks the draft's facts (twice the tokens)
    
The steps are fixed, the same every time:
  1. Public input: every prepared channel in prepared/ (Pol.is today; recorded
     comments later), read whole, with exact counts. It isn't searched: search
     picks what sounds like the question, which isn't a fair sample of opinion.
  2. The record: the official documents, meeting records, and city code,
     searched with the question itself (the same search as the app).
  3. One model call with a fixed outline (REPORT_RULES below). The Sources and
     cautions at the end are added by this script, not the model, so they're
     always complete and correct.

Reports inform decisions; they don't make them: no recommendations.

The model key comes from an environment variable: groq_api (or openrouter_api).
In a Codespace, add it once under GitHub → Settings → Codespaces → Secrets.
"""
import json
import os
import re
import sys
from datetime import date
from pathlib import Path

from models import pick_llm

# ---- Settings (edit these for your community) ----------------------------------
COMMUNITY = "North Liberty, Iowa"
RECORD_COLLECTIONS = {            # collection (folder in data/) -> how the report names it
    "official": "library and city documents",
    "meetings": "meeting minutes and transcripts",
    "city_code": "city code",
}
PASSAGES_PER_COLLECTION = 4   # best passages kept from each collection
MIN_SCORE = -1.5              # search score a passage needs to go in a report (--evidence shows the scores)   
PASSAGE_CHARACTERS = 3000     # longest passage handed to the model (keeps the request small)
REPORT_TOKENS = 3000          # longest report the model may write
MAX_QUERIES = 3
PREPARED = Path("prepared")
REPORTS = Path("reports")
PERSIST_DIR = "storage"

REPORT_RULES = f"""You prepare briefing reports for community leaders in {COMMUNITY}:
city administration, the city council and boards, schools, and business owners.
A report brings together what residents have said and what the community's
record shows, so leaders can make their own decision.

Rules:
- Use only the evidence given below. Never use outside knowledge, and never
  invent a number, percentage, date, or quote.
- Count people, name the channel, and keep channels apart. Write findings like:
  "11 of 14 people agreed in Pol.is; in recorded comments, people explained it
  this way..." Use counts exactly as given. Never add channels' counts together.
- Cite record passages by their tags, like [R3], and Pol.is statements by
  number, like (Pol.is statement 10).
- Inform, don't decide. Never recommend what leaders should do, and don't say
  what the library thinks. Present what residents said and what the record
  shows, fairly, including views that disagree.
- If the evidence doesn't cover part of the question, say so plainly. A gap in
  the record is a finding, not a failure.
- A passage may cover several agenda items. Attach each detail (a vote, a
  comment, "no comments were received") only to the item it belongs to.
- Leave out passages that aren't clearly about the question. Never guess a
  connection ("presumably", "likely refers to").
- Don't name members of the public or repeat personal things they shared;
  describe what was said ("several residents spoke against the cameras").
  Officials and staff acting in their roles may be named.
- Public comment recorded in meeting minutes is resident input too: report
  it as its own channel (about how many spoke, and which way), separate from
  Pol.is. When the record shows a decision was made after public comment,
  say so; don't treat a missing poll question as a gap or suggest polling on it.
- Read votes carefully. "Remove from the table" means bringing a tabled motion
  back up for a vote, not removing the item; report the vote on the motion
  itself. Absence rules apply in every section, including gaps.
- The record passages are search results, not the whole record. If they don't
  mention something, write "the records found don't mention it". Never write
  that the record contains nothing on it, or that the council hasn't acted.
- Consider every Pol.is statement that bears on the question, including
  indirectly (choice, data, human review, cost), not only the obvious one.
- Plain, neutral language. About one printed page. Start with "## Question";
  add no title, preface, or closing note (the sources and cautions are added
  after your report).

Write the report in Markdown with exactly these sections:

## Question
The question, restated in a sentence.

## Short answer
Two or three sentences: what residents said, how widely, and what the record shows.

## What residents said
Channel by channel, with counts. For each statement you use, give its label
(such as "divides the opinion groups") and how the groups split.

## Likely support
One of: broad support, broad opposition, mixed or divided, or not enough input
yet, judged from every channel (Pol.is and public comment alike). Then what it
rests on, with counts. This is an estimate, not a vote on this exact question;
say so.

## What the record shows
Current policies, procedures, city code, and past decisions that bear on the
question, with [R#] citations. Say if the record is silent.

## Where input and record meet
Where they line up, where they conflict, and gaps (something residents care
about that no policy or decision addresses).

## Open questions
What isn't known yet, and whose views may be missing (for example, people who
didn't take part in these channels).
"""


def get_secret(name):
    """A key from the environment (Codespaces secrets become environment variables)."""
    return os.environ.get(name) or os.environ.get(name.upper())


# ---- 1. Public input -----------------------------------------------------------------
def load_public_input():
    """Every prepared channel: a list of the numbers files in prepared/."""
    return [json.loads(p.read_text(encoding="utf-8"))
            for p in sorted(PREPARED.glob("*/*.json"))]

def portion(part, whole):
    """Plain words for a share, so the report never calls 9 of 20 "a majority"."""
    if whole and part == whole:
        return "all"
    if 2 * part > whole:
        return "more than half"
    return "exactly half" if 2 * part == whole else "fewer than half"

def describe_polis(results):
    """One Pol.is conversation, compactly: its counts and labels, statement by statement."""
    groups = ", ".join(f"{letter}: {n}" for letter, n in results["groups"].items())
    lines = [f"CHANNEL: {results['channel']}. Topic: {results['topic']}. "
             f"{results['participants']} participants counted (opinion groups {groups}"
             + (f"; {results['not_yet_counted']} more not counted yet" if results.get("not_yet_counted") else "")
             + f"). Results as of {results['as_of']}. Source: {results['source']}"]
    for s in results["statements"]:
        v = s["votes"]
        split = "; ".join(f"group {g}: {c['agree']} agree, {c['disagree']} disagree, {c['pass']} pass"
                          for g, c in s["groups"].items())
        lines.append(f"- Pol.is statement {s['id']}: \"{s['text']}\" {v['agree']} of {v['voted']} "
                     f"agreed ({portion(v['agree'], v['voted'])}), {v['disagree']} disagreed "
                     f"({portion(v['disagree'], v['voted'])}), {v['pass']} passed. {s['label']}. ({split})")
    return "\n".join(lines)


def describe_input(channels):
    parts = []
    for results in channels:
        if results.get("channel", "").startswith("Pol.is"):
            parts.append(describe_polis(results))
        # Recorded comments and other channels will get their own describe_ function.
    return "\n\n".join(parts) or "No public input has been prepared yet."


# ---- 2. The record -------------------------------------------------------------------
QUERY_RULES = f"""Write up to {MAX_QUERIES} short search queries (2 to 5 words each) for
finding a community's records about the question: library and city documents,
meeting minutes and transcripts, and city code. Search for the subject itself,
not for opinions: leave out words like residents, think, feel, support, should.
Keep names of things (programs, boards, companies), and use the terms a U.S. city
would use. One query per line, nothing else."""

def write_queries(question, llm):
    """Short record searches for the question, written by the model."""
    from llama_index.core.llms import ChatMessage
    reply = llm.chat([ChatMessage(role="system", content=QUERY_RULES),
                      ChatMessage(role="user", content=question)])
    # Tidy each line: drop list markers like "1." or "-" and surrounding quotes
    lines = [re.sub(r"^\s*(?:[-•*]|\d+[.)])\s*", "", line).strip().strip("\"'")
             for line in reply.message.content.splitlines()]
    return [line for line in lines if line][:MAX_QUERIES] or [question]

def search_record(queries):
    """The best passages from each record collection for these queries, tagged
    R1, R2, ... A passage found by more than one query is kept once, with its
    best score. Returns (text for the model, list of (tag, source label))."""
    from llama_index.core import Settings, StorageContext, load_index_from_storage
    from llama_index.embeddings.huggingface import HuggingFaceEmbedding
    from search import EMBED_MODEL, HybridSearch, make_reranker
    from sources import friendly_source

    Settings.embed_model = HuggingFaceEmbedding(model_name=EMBED_MODEL)
    index = load_index_from_storage(StorageContext.from_defaults(persist_dir=PERSIST_DIR))
    reranker = make_reranker()
    blocks, sources, scores = [], [], []
    for name, label in RECORD_COLLECTIONS.items():
        searcher = HybridSearch(index, name, reranker)
        best = {}
        for query in queries:
            for n in searcher.search(query):
                pid = n.node.node_id
                if pid not in best or n.score > best[pid].score:
                    best[pid] = n
        for n in sorted(best.values(), key=lambda n: n.score, reverse=True)[:PASSAGES_PER_COLLECTION]:
            source = friendly_source(n.node.metadata)
            if n.score < MIN_SCORE:   # too weak a match: left out, but shown by --evidence
                scores.append(f"left out ({n.score:.1f}): {source}")
                continue
            tag = f"R{len(sources) + 1}"
            scores.append(f"[{tag}] ({n.score:.1f}): {source}")
            text = n.node.get_content().strip()[:PASSAGE_CHARACTERS]
            blocks.append(f"[{tag}] ({label}) Source: {source}\n{text}")
            sources.append((tag, source))
    record_text = "\n\n".join(blocks) or "No passages in the record matched this question."
    return record_text, sources, scores


# ---- 3. The report -------------------------------------------------------------------
CHECK_RULES = """You check a draft report against the evidence it was written from.
Find every number, count, percentage, vote, and date in the draft, and every
claim that something is absent (such as "no policy addresses it" or "the
council hasn't acted"). Check each one against the evidence:
- If it doesn't match the evidence, correct it from the evidence.
- If an absence claim says more than the passages show, rewrite it as
  "the records found don't mention ...".
- If a statement has no support in the evidence at all, remove it.
Change nothing else: keep the sections, their order, and the wording. Reply with
only the corrected report, starting with "## Question"."""


def evidence_for(question, input_text, record_text):
    """Everything the model reads: the question, the public input, and the record."""
    return (f"QUESTION: {question}\n\n"
            f"PUBLIC INPUT (read whole, with exact counts):\n{input_text}\n\n"
            f"THE RECORD (search results):\n{record_text}")


def write_report(evidence, llm):
    from llama_index.core.llms import ChatMessage
    reply = llm.chat([ChatMessage(role="system", content=REPORT_RULES),
                      ChatMessage(role="user", content=evidence)])
    return reply.message.content.strip()


def check_report(draft, evidence, llm):
    """A second pass: the model checks the draft's facts against the evidence and
    fixes what doesn't match. Checking is an easier job than writing, so it
    catches misread numbers and votes. A person still reviews the result."""
    from llama_index.core.llms import ChatMessage
    reply = llm.chat([ChatMessage(role="system", content=CHECK_RULES),
                      ChatMessage(role="user", content=f"EVIDENCE:\n{evidence}\n\nDRAFT REPORT:\n{draft}")])
    checked = reply.message.content.strip()
    if not checked.startswith("## Question"):
        print("Note: the check didn't return a report, so this is the unchecked draft.", file=sys.stderr)
        return draft
    return checked


def closing(channels, sources, model_label, checked):
    """Sources and cautions, written by this script so they're always complete."""
    lines = ["## Sources and cautions", ""]
    for results in channels:
        lines.append(f"- **{results['channel']}:** {results['topic']}, {results['participants']} "
                     f"participants, results as of {results['as_of']} ({results['source']})")
    for tag, source in sources:
        lines.append(f"- [{tag}] {source}")
    lines += ["",
              "*The people who took part chose to; they aren't a random sample of residents, "
              "and with small numbers one person can move a percentage a lot. This report was "
              f"drafted{', then checked against its sources,' if checked else ''} by an AI model "
              f"({model_label}); a person should still check it before relying on it. It informs "
              "a decision; it doesn't make one.*"]
    return "\n".join(lines)


def slug(text):
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")[:60]


def main():
    args = sys.argv[1:]
    flags = {a for a in args if a.startswith("--")}
    question = " ".join(a for a in args if not a.startswith("--")).strip()
    if not question:
        sys.exit('Ask a question, for example: python report.py "Should the city use AI chatbots?"')

    model_label, llm = pick_llm(get_secret, context_window=32000, max_tokens=REPORT_TOKENS)
    channels = load_public_input()
    input_text = describe_input(channels)
    queries = [question] + write_queries(question, llm)   # the question itself too, so poor queries can't lose the key passage
    record_text, sources, scores = search_record(queries)

    if "--evidence" in flags:   # what the report would be built from, without writing it
        print(f"QUERIES: {' | '.join(queries)}\n\nSEARCH SCORES (cutoff {MIN_SCORE}):\n"
              + "\n".join(scores)
              + f"\n\nPUBLIC INPUT:\n{input_text}\n\nTHE RECORD:\n{record_text}")
        return

    evidence = evidence_for(question, input_text, record_text)
    draft = write_report(evidence, llm)
    checked = "--check" in flags
    body = check_report(draft, evidence, llm) if checked else draft
    report = (f"# Report: {question}\n\n*Prepared {date.today():%B} {date.today().day}, "
              f"{date.today().year}. Record searched for: {'; '.join(queries)}*\n\n{body}\n\n"
              f"{closing(channels, sources, model_label, checked)}\n")
    print(report)
    if "--save" in flags:
        REPORTS.mkdir(exist_ok=True)
        path = REPORTS / f"{date.today():%Y-%m-%d} {slug(question)}.md"
        path.write_text(report, encoding="utf-8")
        print(f"Saved: {path.as_posix()}")
        if checked:
            path.with_name(path.stem + " (draft before check).md").write_text(draft + "\n", encoding="utf-8")
            print("Also saved the draft from before the check, to compare.")


if __name__ == "__main__":
    main()