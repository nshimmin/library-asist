# Library Assistant — Project Notes

Running notes for the North Liberty library/city RAG assistant (GitHub: `nshimmin/library-asist`, hosted on Streamlit Community Cloud). Last updated Nov 17, 2026.

**Working principles:**
- Avoid temporary fixes. Wait until a good, lasting fix is possible.
- End goal: package this so other communities and libraries can implement it as easily as possible. Keep the **Implementation Guide** (project doc) current with how-tos and everything included.

## Roadmap

- **Now (next few weeks):** Nick uses and improves the app himself as the main tester.
- **Milestone 1:** Hand off to library staff for testing and use. Staff only, not the public.
- **Later:** Public use, once it's been well tested.
- **Future phase:** Make it easy for other libraries to copy (settings file for library name, documents, and prompt).

**Resident input sources (planned):** audio transcripts and Pol.is surveys.

## Next up (updated Dec 14)

**Done Nov 4:** heading-aware chunks, hybrid search (meaning + keyword), reranker (MiniLM) with a score cutoff, passages handed to the model with source labels, and the "How I found this" panel.
**Done Nov 13:** notary and driver's license FAQ entries; Room Reservations page corrected; November 2026 policy manual; short-query tool description; no citation marks.
**Done Nov 16:** official documents and meeting transcripts searched separately (PR #4); automatic reload of a new index; example queries in tool descriptions.
**Done Nov 17:** interface styling (PR #6); source line on every chunk (PR #5, rebuilt): not-found questions now score about −11, far below the −7 cutoff; section-level departments on the Boards & Commissions page (PR #7): trustees section back to #2 for "library board meeting." See the decisions log.
**Done Nov 17–18:** front door step 1, folders as collections and incremental builds (PR #10, merged; answers solid in the app). Step 2a, `intake.py` with an inbox (PR #12).
**Done Nov 25:** Harm Reduction Vending Machine entry in the staff FAQ (where replacement stock is kept, who to tell), and the FAQ's broken link fixed (PR #11). WhoFi calendar snapshot removed (its robots.txt blocks automated access); Nick asked the director to request the RSS feed and permission from WhoFi. See the decisions log.
**Done Nov 25:** front door step 2b, the city code (branch `city-code`): `intake.py` splits a code of ordinances by chapter (`city_code.py`), Chapter 22 filed in a new `city_code` collection, and the app has a third search tool. **Dec 4:** Chapter 22 tested in the app (Nick: good), linked to its page on American Legal, and labeled "Library" (see "What department means" under How the pieces fit). **Still to do:** add more chapters in blocks (each needs its web address in `sources.json`); the full test with all chapters loaded (previewed Nov 25, see the decisions log).

**Done Dec 4 (PR #17, merged and spot-checked):** the live events tool. WhoFi gave permission (via the director) to fetch the calendar's iCal feed; `events.py` reads it (at most once an hour), expands repeating events, and the assistant's new `get_upcoming_events` tool returns upcoming programs grouped by title with their dates. Nick checked the real feed with `python events.py` and the storytime, kids' programs, ESL, and "this weekend" questions in the app: all good.

**Dec 4:** the answers' tone made warmer and more conversational (prompt only); tested Dec 14, reads well.

**Decided Dec 4 (Nick):** the library's and city's own websites are public record and fine to use. The library site's `Content-Signal` line (silent on `ai-input`) no longer needs a decision. The intake report still flags it each run; optional later tweak: a short "sites we've reviewed" list in `intake.py` so the report says "reviewed" instead of asking again (also useful for other libraries, who'll make their own call).

**Where the work happens (updated Dec 1):** back in the **claude.ai Project chat** for building as well as planning (Nick: the chat does a better job). Claude makes branches and pull requests; Nick reviews and merges, and runs `build_index.py`, `intake.py`, and `check_search.py` in the Codespace (Claude's workspace can't download the AI models). The docs stay in the repo's `docs/` folder, the one home for both. Claude Code built front door steps 1–2b (Nov 17–25).

### Now (Dec 14)
- **City code, Block A: done (Dec 14).** Chapters 15–21 (Mayor through City Administrator) and 23–26 (Parks and Recreation Commission, Tree and Storm Water Board, Cemetery Board; 25 repealed and skipped) filed with `python intake.py --chapters 15-21,23-26` (no spaces in the list: a space after the comma made the script stop at 21). 10 chapters, 69 sections; departments came out right on their own. Chapters without their own link cite the city's Codes & Ordinances page (`CITY_CODE_HOME` in `sources.py`); Chapter 22 keeps its American Legal link. `check_search.py --city_code`: "parks commission powers" → 23.05 Duties #1 (6.04); "mayor veto" → 15.02 Powers and Duties #1 (3.34); "city clerk duties" → Clerk sections (7.47, 6.96). **Board questions now search both** the web pages and the city code (prompt edit, Dec 14) after "What does the parks commission do?" searched only the web pages. **Tested in the app (Dec 14, Nick): good.** Later blocks: everyday rules (136 sidewalks and snow, 69 parking, 55–57 animals, 53 noise, 105–106 trash, 47 park rules), then the rest.

### Next (Dec 15): local history from archive.org (Nick: high priority)
The library's digital history collection on archive.org (`northlibertydigitalhistory`, maintained by Nick with a controlled subject vocabulary) is the official home for these items, so it's a refresh-from-official-home source, not a hand upload.
1. **Inventory first (read-only):** a small script, run in the Codespace, lists every item in the collection and which text files it has. Nick (Dec 15): mostly OCR text, often inside a `.tar.gz`; not every item has OCR; count unknown.
2. **Import into `data/history/`:** for each item, the plain text (archive.org's OCR text, or text pulled from the archive file), with the title, date, creator, subjects, and description at the top so the search can use them; catalog entry linking to the item's archive.org page; department Library. Items without text could still be included as catalog records (title, date, subjects, description) so the assistant can point people to them; to decide after the inventory. It only reads the item metadata, never changes it.
3. **A "local history" search tool** whose description keeps place names and eras (the other tools drop the town's name).
4. **A place-names reference** written by Nick (North Bend → North Liberty, and any others).
5. **Weekly check for new or changed items**, as part of the refresh workflow.
Claude's workspace can't reach archive.org; the Codespace and the GitHub workflow do the fetching.

### Keeping sources current (Nick, Dec 14): the next priority, in this order
Nick's concern: uploading copies by hand propagates old information. **The rule:** every source is either (a) **read live** (like events), (b) **refreshed automatically on a schedule from its official home** (anything with a web address), or (c) **the official home itself** (the staff FAQ). A hand-uploaded copy is the exception, only for things with no online home, and it always shows its date.

1. **Scheduled refresh with GitHub Actions: done (Dec 15).** `.github/workflows/refresh.yml`, built by Nick in three steps (run by hand and report; save with `contents: write`; weekly schedule, Mondays 9:00 UTC / 3 AM Central, and `git pull --rebase` before pushing). It re-downloads every web page, rebuilds only what changed, and commits as `github-actions[bot]` only when something changed; the run summary shows the intake report. First save: the city had removed the Cemetery Board section from its Boards & Commissions page. GitHub pauses schedules on public repos after 60 days without activity (it emails first; re-enable on the Actions tab). Still to add: the staleness list and build report. *Original plan:* Once a week, GitHub re-downloads every web page (`intake.py --refresh`), builds only what changed, and commits the new index; the app reloads on its own. Same job: the warnings and the build report (a shelf list), plus a **staleness list**: any source not refreshed in, say, 30 days.
2. **"As of" dates in answers.** Each citation shows when its source was last checked or what version it is: "Room Reservations (checked Dec 12)", "Library Policy Manual (November 2026)", "City Code (copy as of [supplement date])"; meetings already carry their dates. Needs a "checked" date in `sources.json`, written by `intake.py`, and shown by `friendly_source()`. Makes stale information visible instead of silent.
3. **The policy manual from its official link,** if the library posts it online (question for Nick), so the weekly refresh picks up new versions. If not: a dated upload, replaced whenever the board revises a policy.
4. **The city code:** ask the city clerk for permission to read the live online code (`ai-input`), which would then refresh weekly like a web page, or at least for update alerts when the code is amended. Fold it into the CivicClerk conversation.
5. **New meetings imported automatically,** after the YouTube captions question is settled (see the divergence noted Nov 18).

### Document intake ("front door"), in this order
1. **Folders as collections, plus incremental builds.** *(Done Nov 17, PR #10.)* Each folder in `data/` is one collection with its own search tool (`official/`, `meetings/`, `city_code/`), replacing the file-name rules (`video_`, `code_`). Builds remember a fingerprint of each document and only process new or changed files, so a large document costs its build time once and a small edit takes seconds.
2. **One import script with an inbox.** *(Built in two parts, Nick's choice Nov 18: **2a** `intake.py` for web links, YouTube links, and files, replacing the old import scripts (done, PR #12); **2b** the city code: chapter splitting, a `city_code` collection and its search tool, starting with Chapter 22 (built Nov 25, branch `city-code`); later, a test with all chapters loaded.)* Librarians drop any file in `inbox/` (or add a link to `inbox/links.txt`). The script identifies what it is (YouTube link → meetings; web link → official; code-of-ordinances layout → city code, split by chapter; transcript layout → meetings; anything else → official, the safe default), converts it to text with headings, files it in the right collection, adds its title, department, and link to `sources.json`, keeps the original in `sources_raw/`, and writes a report flagging anything it wasn't sure about. Replaces `webimport.py`, `youtubeimport.py`, `pdfimport.py`, and the code splitter. First real test: City Code Chapter 22.
3. **Automatic builds with GitHub Actions** *(now item 1 of "Keeping sources current" above, with a weekly refresh)* (free for public repositories): when something lands in the inbox or `data/`, run the import script and the build, then commit the index; the app reloads on its own. Include simple checks that warn (never move files): a transcript-looking file outside meetings, a code chapter outside city code. Plus a build report listing every document's collection, title, department, and chunk count (a shelf list).
4. **Converters and the settings file.** pymupdf4llm for PDFs (headings and page numbers), MarkItDown for Word, PowerPoint, and Excel. Folder descriptions (which tell the assistant when to search each collection) and department rules go in the settings file for other libraries.
   - **City codes from other publishers (planned Nov 25).** `city_code.py` knows one layout: Iowa Codification's model code as plain text (`CHAPTER 22`, then `22.03 TITLE.` sections), which many Iowa cities share. Other publishers number differently: Municode (`Sec. 2-31`), American Legal's own codes (`§ 32.01`), General Code/eCode360, and codes organized by Title, Chapter, and Article. Plan: move the chapter and section patterns into the settings file, with ready-made patterns for the common publishers, each tested against a real code from that publisher (obtained the way North Liberty's was, as a file from the city, not scraped). PDF and Word copies of a code go through the converters first. Until then, a file that calls itself a code (e.g. "Code of Ordinances" near the top) but isn't in a known layout is held in the inbox with instructions, instead of landing in `official/` as one huge document.

**Scaling limit to plan for:** the index is saved as files in the repo (16 MB at 1,201 chunks). GitHub rejects single files over 100 MB, which a library with years of meeting videos would eventually reach. Fix when needed: a small database file built for this kind of search.

### Before staff testing (milestone 1)
- Move the gap log out of the public repo; confirm the Iowa Code §22.7 question with the director.
- Decide on rate limits: Groq's free tier allows about one question a minute in total (a small paid tier, or "one at a time" expectations).
- A one-page staff guide (what it covers, what it doesn't, how to report a bad answer), and ideally a "this answer was wrong" button feeding the private log.
- **Always-on hosting (Dec 14).** Streamlit's free hosting sleeps after 12 hours without visitors, and an app embedded in another page can't be woken from inside the frame. Keep-alive pings were ruled out (a workaround, not a fix). For staff testing: a paid host for a few months, about $25–30/month (Hugging Face Spaces paid CPU, ~$0.03/hour and never sleeps, plus PRO if it must run as a Docker Space; or Render's 2 GB plan, ~$25/month; the $7 plan's 512 MB is too small). Long term: ask city/library IT about hosting it themselves (community-owned per the proposal, private logs, staff sign-in with Microsoft accounts, a step toward offline). Decision for Nick and the director; check prices on the vendors' pages.
- **A SharePoint staff page (Dec 14).** The app embedded with SharePoint's Embed web part (`https://<app>.streamlit.app/?embed=true`; a site collection admin must add `streamlit.app` under HTML Field Security), an "Open in a new tab" link (always works, and wakes a sleeping app), the one-page staff guide, and a "report a bad answer" link. Can also be pinned as a Teams tab. Embedding doesn't make the app staff-only.
- **A staff collection (Dec 14).** `data/staff/` with its own search tool ("staff resources": how-to questions about library work, never patrons' service questions), for the Opening and Closing Procedures (moved from `official/`) and the library's **orientation material** (Nick: add it for staff). Nick: these are public-safe ("not anything secretive"), so the reason is audience and search quality, not secrecy: "What time does the library close?" shouldn't compete with the Closing Procedures. `intake.py` already files `inbox/staff/` into `data/staff/`. Open question: the orientation material's format (Word or slides need the converters, front door step 4).
- **Public and staff apps (Dec 14).** Same code, one setting: the staff app includes the staff tool, the public app leaves it out. A private repo and sign-in are needed only if confidential material ever comes along.

### Other open items
- **Staff-only details before public use (Nov 25).** Some sources are staff procedures (Opening and Closing Procedures; the FAQ's Harm Reduction Vending Machine entry names staff and where replacement supplies are kept). They're fine for staff testing, and the repo is public either way. Before public use, decide whether staff procedures move to a staff-only collection (searched only in a staff version of the app) or get rewritten for the public.
- **"Ask when unclear" (Nick, Nov 13).** When a question doesn't say which department and the passages cover more than one, the assistant asks. Search first, ask only if results disagree. Department labels are now in place; still needs conversation memory (browser session only, never saved) and a prompt rule. Test case: "Can I renew my license?"
- **Routing tests** in the test set (which tool the assistant picks), including the mixed question and the advisory-board question.
- **FAQ usage counter.** A second GitHub issue; each answer citing the FAQ adds a comment (question and time only). Data for the website team.
- **Embedding model upgrade experiment** (e.g., bge-base), measured with `check_search.py`. One change at a time.
- **Compare chat models using the test set.** gpt-oss-120b (current), Qwen 27B on Groq ("preview"), OLMo 3.1 32B via OpenRouter (fully open). Make the Groq model name a Streamlit secret.
- **Show sources without relying on the model.** The app could display the source list itself.
- **Pin package versions before packaging** (an unpinned install stalled 15+ minutes on Nov 4).
- **Optional `run_tests.py`** to run the test set automatically and save a report.

## Search diagnosis

**Nov 3 (from `check_search.py`):**
- **Scores bunch together.** With bge-small, right answers scored about 0.65–0.79; not-found questions (telescope, passport photos) topped out around 0.60–0.64. A score cutoff alone can't separate good from bad.
- **Website menus polluted results.** About half of each saved library page was the navigation menu ("Library Board," "Event Calendar"…). Fixed Nov 4 with trafilatura.
- **Meeting transcripts crowd out direct answers.**
- **The staff FAQ searches very well** (0.791 for notary).

**Nov 4:**
- **Correction:** the trustees *were* being found after cleanup. Their chunk started with the end of the previous board's section, so the 65-character preview looked like the wrong board. Heading-aware chunks fix this.
- **trafilatura dropped event titles** from the WhoFi calendar (titles are links). Fixed with `WHOLE_PAGE_URLS`: listing pages are saved whole with `html2text`.
- **Keyword search finds specific terms meaning search misses** (fax, "$3 free").
- **"When is the next library board meeting?" needs a better source,** not just better search (Nick's observation). The boards page gives only a rule ("usually meets the third Monday"); there's no official calendar of actual upcoming meeting dates in the documents. See "Waiting on others / sources needed."
- **The chat model can't fix search misses**: it only sees what search hands it. A bigger embedding model might help ranking; tested later, separately.

**Nov 4, full baseline (see Test Questions doc):**
- **Same score on both runs for every question,** so the misses are systematic.
- **Transcripts still crowd out official sources.** For Q1 the model took "the 11th" from another board's "next meeting" talk and stated it as the Library Board's date. The "third Monday" rule is inside the trustees chunk (mostly names), so it wins for "who is on the board" but loses for "when is the next meeting." The bylaws say the board meets ten times a year on dates set at its annual meeting. Keyword search for "kids programs" returns only transcripts (Q10).
- **Keyword search depends on word roots.** The stemmer trims "notarized," "notarize," and "notarization" to `notar` but "notary" to `notari`. A "notary" query barely matches the FAQ.

## Waiting on others / sources needed

These are parked until an official, lasting source is available. No temporary workarounds.

- **WhoFi event calendar: permission received (Dec 3, 2026).** WhoFi confirmed, through the director, that the assistant may fetch the calendar's iCal feed (`https://northliberty-ia.whofi.com/calendar/ical`) automatically. Keep the written confirmation on file: WhoFi's robots.txt still blocks automated tools in general, and this permission is what makes the feed usable. Built into `events.py` (see "Events calendar").
- **CivicClerk meeting data (upcoming board and commission meetings, agendas)** → then build a meeting-schedule tool (Q1). The city publishes meetings through a CivicClerk portal, which is a JavaScript app the web import can't read. Its behind-the-scenes data feed is undocumented, so we won't build on it without permission.
  - **Nov 4:** Nick subscribed to CivicClerk notifications to see whether they include stable links (e.g., to agenda PDFs or calendar files) that could serve as an official source.
  - **If not:** ask the city clerk's office (or whoever manages the portal) whether there's an official feed or export (RSS, iCal, data export), or permission to use the portal's data feed and whether CivicPlus documents it.
  - Older meeting pages and agenda packets on `northlibertyiowa.org/meetings/…` are an archive from before CivicClerk. (The boards page is on `northlibertyiowa.gov`; confirm which domain is current.)
  - Until then: Q1 is a known source gap. The assistant can cite the "usually meets the third Monday" rule but shouldn't present it as a confirmed date.
- **Fax needs a clear home in an official document (Q8).** The only mention anywhere is one sentence in the Proctoring policy (Policy Manual p. 23, item G: "Faxing services are provided at no cost"), so answers tie faxing to exam proctoring. No search change can fix what the document doesn't say. Lasting fix: a line about faxing in the policy manual's Equipment Use section at its next revision, or on the services page below. Not duplicated in the FAQ.
- **City Code, Chapter 22 "Public Library" (source candidate, Nov 16).** Defines the library board's powers (the bylaws, p. 29, point to City Ordinance 08-21). The policy manual calls the board "advisory" (p. 4) while nearly every policy says "Reviewed/Approved by the Library Board of Trustees," so the documents alone can't say what the board can do. The code is hosted by American Legal Publishing (`codelibrary.amlegal.com/codes/northliberty/…`), linked from the city's Codes & Ordinances page. **Nov 16: robots.txt checked.** It blocks AI training crawlers by name and, for everyone else, sets `Content-Signal: search=yes, ai-train=no, use=reference`. It says nothing either way about `ai-input` (feeding content to an AI for answers, which is what this assistant does). Not a clear permission, so we don't import from American Legal's site. **Nov 16:** Nick obtained the full code as a text file; its own notice (Iowa Codification, Inc.) permits copies for the city's officials, employees, and citizens. **Nick's decision: the code is public and fine for reference use** (helping people find the law as it exists). Removed from `data/` for now (as one file it would be 815 chunks against 123 official ones); it will come back **in blocks** through the import script, as its own "city code" collection with one file per chapter and one chunk per section, starting with Chapter 22. Section 22.03 settles the board question: the board has "charge, control and supervision of the library… subject to approval of the City Council." **Future (sustainability):** ask the city clerk about permission for the live online code (`ai-input`) or update alerts when the code is amended, so the copy doesn't go stale. **Nov 25: Chapter 22 is in** (its own `city_code` collection and search tool, step 2b). Still needed: each chapter's web address (where the city links to its online code) in `sources.json`.
- **Library services page on the official website** (notary, fax, printing, scanning, etc.). Nick has little say over website content, so the gap log and FAQ usage counts will provide the data to make the case. When a page is published, add it with `intake.py` (its address in `inbox/links.txt`), point the matching FAQ entries to it, and rebuild the index.

## Future tasks, goals, and ideas

- **Meeting-schedule tool** once an official CivicClerk source is available. Same live-tool approach as events (read live, upcoming only, today's date). Agendas would also add written meeting content alongside the video transcripts.
- **Add the services page** once it's on the library website.
- **Move the gap log and FAQ counter to a private location before staff or public use** (see Privacy below).
- **Try Sensemaker for theming resident input.** Run its topic-discovery step on a small practice file (made-up comments or a public Pol.is dataset) in Codespaces, using gpt-oss-120b on Groq, **not** its Gemini default. See the Sensemaker section below.
- **Convert resident input to Sensemaker's format.** Small scripts to turn Pol.is exports and audio transcripts into a `participant_id` / `survey_text` CSV.
- **Combine themes with local information.** Connect Sensemaker's themes to the app's document search (meeting minutes, policy, history) to produce one report for the council (proposal Q22).
- **Feedback loop.** Record the council's response and show residents how their input was used (proposal Q22).
- **Private storage for resident input.** Pick a place outside the public repo before collecting real input.
- **Offline version.** Run on library hardware with a local open model. See the offline section below.
- **Public-interest model hosting.** Consider Public AI (OLMo, Apertus) instead of Groq, especially once resident input is involved.
- **Add an open-source license** once code ownership is confirmed with the library or city. See License notes.
- **Settings file for other libraries** (library name, documents, prompt), so each community can own its own copy (proposal Q23). Should include the community's name and its **historical place names**.
- **Community history collection.** When local history is added (e.g., the archive.org oral histories), give it its own collection and search tool, like the meetings split. In history, place names and eras are often the question, so its tool description should keep them (the present-day tools tell the assistant not to add the town's name). Don't strip the town's name in code, since that would break history searches.
- **Place names reference.** A short document listing each historical name of the community, its era, and what it's called now. Keyword search can't connect an older name to "North Liberty"; this document bridges them and is useful to patrons too. Same idea as the FAQ's "Also asked as" line.

## Content sources: what makes a good one

- **Official and public:** published by the library or city, so residents can check it (proposal Q23).
- **Citable:** has a stable web address the answer can link to.
- **Maintained:** kept current by the people responsible for it.
- **One home for each fact.** If information is already in an official document or page, the assistant should find it there; copying it into the FAQ creates a second version that goes out of date. When the official wording is unclear or incomplete, fix it at the source.
- **"No" entries are useful too.** A discontinued service people still ask about (the old driver's license kiosk) gets an FAQ entry that clearly says no, since outdated unofficial pages still say otherwise. It's the only way the assistant may answer "no": a document must say so.
- **Staff FAQ (only for information published nowhere else, e.g., notary, driver's license kiosk):** meets these when entries are staff-confirmed, the file is public (linked on GitHub), and it's kept up to date. It's the library's own documentation, not a stopgap. Short Q&A entries also search very well, especially when they include the words patrons use ("Also asked as:").
- **Time-sensitive information** (events, upcoming meeting dates) needs a live official source (feed/calendar), not a saved snapshot. **Meeting transcripts are a record of what was said, not a schedule:** their "next meeting is on the 11th" means a different month by the time someone asks.
- **Vendor platforms** (WhoFi, CivicClerk) often hold the official data but show it through JavaScript apps. Use their official feeds or exports, or get permission; don't build on undocumented feeds that can change without notice.
- Social media posts don't meet these. When information exists only there, the lasting fix is getting it published on the official site, which helps patrons directly too.
- The gap log and FAQ counter show which information matters most to people, which makes a good case to the website team for what to publish.
- **When a question keeps failing, check whether a good source exists at all.** Sometimes the fix is better information, not better search.

## Privacy

- **Library records are generally public, but patron records likely aren't.** Iowa Code §22.7(13) keeps library records confidential when they would reveal the identity of a patron requesting "an item or information from the library." A log of patron questions may fall under this. Confirm with the director (not legal advice).
- **Design rule:** log only the question text, date, and time. No names, emails, IP addresses, or anything identifying who asked. Applies to both the gap log and the FAQ counter.
- **Before staff or public use:** move the logs out of the public repo (e.g., a private repository just for logs), and tell users that questions are logged to improve the tool. Questions can contain personal details ("my son Jake needs…").
- **Resident input** (audio transcripts, Pol.is) needs the same care: private storage, nothing identifying in the public repo.

## Choosing a model (notes, Nov 2, 2026)

- **A model's training date matters less here.** With RAG, answers come from the documents, not the model's memory. What matters is reliable tool calling, following instructions, and sticking to the passages.
- **gpt-oss-120b is still the strongest option on Groq's free tier** and was picked partly for size; smaller models garbled tool calls in earlier testing.
- **Groq free tier (Sept 2026):** gpt-oss-120b, gpt-oss-20b, Llama 3.3 70B (older, more restrictive license), Llama 3.1 8B, and a newer Qwen 27B listed as "preview" (could change or disappear).
- **All candidates are open-weight**, so any of them meets proposal Q20.
- **What it is:** a retrieval-augmented (RAG) assistant built on an open-weight language model. The LLM is one swappable part; the documents, search, agent, and app around it are what make it local and checkable.
- **Two models, two jobs:** the embedding model decides what gets *found*; the chat model only writes from what it's given. Search problems are fixed in the data, chunking, and search steps (or with a better embedding model), not by switching chat models.
- **Model habits show up in answers.** gpt-oss was trained to cite web results with marks like `【1】`; the prompt has to ask it not to. Expect each model to have its own quirks when comparing.

## Events calendar (WhoFi)

- **Current (Dec 3): read live, not indexed.** `events.py` downloads the calendar's iCal feed (`https://northliberty-ia.whofi.com/calendar/ical`) at most once an hour and keeps it in memory. When someone asks about programs, the assistant calls `get_upcoming_events(days, keyword)`, which returns upcoming events (default 14 days, at most 60) grouped by title: each title once, with its next dates and times, tags, location, a short description, and its link. Grouping keeps the list short enough for Groq's free-tier limits; at most 40 titles and 6 dates per title.
- **What it handles:** repeating events ("every Friday") and their skipped dates, times in UTC or local time, all-day events (closures), cancelled events (left out), HTML in descriptions (stripped), and events in progress ("happening now"). `keyword` is only for one named program ("storytime", "ESL"); broad questions ("programs for kids") get the full list so the assistant can pick.
- **Tidied for WhoFi's format (Dec 4, after checking the real feed):** WhoFi sends each date as a separate event (no repeat rules), about 100 events (a few weeks ahead), times in UTC, no audience tags, and descriptions that start with the library's name and end with the event's link. `events.py` drops the repeated name and link, says the shared street address once, links the event page without `?method=ical` (which downloads a calendar file), treats midnight-to-11:45 PM items as all day, and tells the assistant how far ahead the calendar reaches, so "nothing in February" isn't mistaken for "not posted yet." A 14-day list is about 1,000 tokens.
- **Source note for staff:** many WhoFi events have no description, and none carry an audience tag, so the assistant infers who a program is for from its title. A one-line description with the age group ("for ages 2–3") in WhoFi makes answers better: a fix at the source.
- **If the feed can't be reached,** the tool says so and points people to the calendar page, instead of failing or saying "couldn't find."
- **Permission:** WhoFi's robots.txt blocks all automated tools except ones it names (Google, link previews), which is why the Nov 25 snapshot was removed. WhoFi gave the library permission for this feed (Dec 3, 2026). The requests identify themselves ("MordecAI, North Liberty Library assistant").
- **Checking it:** `python events.py` shows what the assistant would get (`python events.py 30 storytime` for 30 days of one program; `--raw` for the feed as sent). Claude's workspace can't reach WhoFi, so run it in the Codespace.
- **Other libraries:** get your calendar vendor's iCal feed address and their permission, then change `EVENTS_FEED_URL` and `EVENTS_PAGE_URL` at the top of `events.py` (later: the settings file). iCal is a standard most calendar vendors offer.
- **Data note:** the ESL listing said 3:00–4:00 pm while its description said "every Tuesday evening at 7pm." Check it in WhoFi.
- **Proposal fit:** events are "local information" (Q22). No divergence.

## Current setup

| Piece | What we use | Open? |
|---|---|---|
| Chat model | `openai/gpt-oss-120b` via Groq (free tier) | Open-weight (Apache 2.0). Meets proposal Q20. |
| Embeddings (search) | `BAAI/bge-small-en-v1.5` | Open (MIT) |
| Keyword search | BM25 (`llama-index-retrievers-bm25`, bm25s, PyStemmer) | Open source |
| Collections | One per folder in `data/`: `official/` (109 chunks), `meetings/` (1,078), and `city_code/` (12, Chapter 22 only), searched by separate tools | (design) |
| Reranker | `cross-encoder/ms-marco-MiniLM-L-6-v2` | Open (Apache 2.0) |
| Events | Library's WhoFi calendar, iCal feed read live by `events.py` (`icalendar`, `recurring-ical-events`) | Open source (BSD 2-Clause / LGPL 3.0) |
| Framework | LlamaIndex | Open source (MIT) |
| Web import | trafilatura (main content) + html2text (listing pages) | Open source (Apache 2.0 / GPL 3.0) |
| Interface | Streamlit | Open source (Apache 2.0) |
| Hosting | Streamlit Community Cloud | Free hosted service |
| Workspace | GitHub Codespaces (default setup) | Free monthly hours |

Ready but switched off: **OLMo 3.1 32B Instruct** (Ai2, fully open: weights, training data, and code) via OpenRouter. It turns on automatically when an `openrouter_api` secret is added in Streamlit, and switches off when the secret is removed.

## How the pieces fit

- **Source references.** Each answer ends with a "Sources:" list. `friendly_source()` in `sources.py` turns file names into readable labels:
  - Files listed in `sources.json` show their title and web address.
  - Meeting videos show the meeting name and a YouTube link.
  - PDFs show the document name and page number.
  - Anything else shows its file name without the extension, so name new files descriptively.
- **`sources.json`** is the "card catalog" of titles and web addresses. `intake.py` adds an entry for each document it files (title, web address, and `via`: web, youtube, or file), keeping entries and fields added by hand (like departments). It sits outside `data/` so it isn't indexed as a document. The app falls back to plain file names if the file is missing or has a JSON error.
- **Web import.** `intake.py` downloads each page listed in `inbox/links.txt` (and `--refresh` re-downloads every page whose catalog entry says `"via": "web"`), after checking the site's robots.txt. Normal pages: trafilatura keeps the main content and drops menus and footers. Pages on `WHOLE_PAGE_URLS` (listing pages like the calendar): saved whole with html2text. Saves `data/web_N.txt` (numbered by list position, so add new URLs at the end) and records title and address in `sources.json`. If a page can't be downloaded or has no content, it keeps the old copy and says so.
- **What "department" means (Dec 4):** what a document is **about**, i.e. which office you'd ask, not who issued it. City Code Chapter 22 is about the library, so it's labeled "Library" even though the city council enacted it (the title, "City Code Chapter 22," already says it's city law). The search and the planned "ask when unclear" rule need the subject. `intake.py` no longer stamps code chapters "City"; `sources.py` works the department out from the chapter title with the same rules as boards and meetings ("Public Library" → Library, "Parks…" → Parks and Recreation Commission). A department set by hand in `sources.json` still wins.
- **Chunking.** `build_index.py` cuts at headings first, then splits long sections to ~512 tokens. Settings live in `search.py`, shared with the app.
- **Search (`search.py`).** Meaning search and keyword search each find 20 candidates; the lists are merged (Reciprocal Rank Fusion); the reranker scores them; passages scoring at least −7.0 go to the model, up to 5.
- **Today's date.** `ask_agent` sends a separate system note ("Today is …", Central time) with every question. It isn't in the main prompt because the prompt is built once at startup.
- **Dollar signs.** Answers are escaped (`$` → `\$`) before display, because Streamlit treats text between two `$` signs as math.
- **"Not found" isn't "no."** Not-found answers start with "I couldn't find anything about [topic] in our documents," suggest asking staff, and never imply "no" or reason from what a list leaves out. The prompt includes a worked example. Past events are marked as passed.
- **Gap log.** When an answer contains "couldn't find anything," `log_gap()` posts the question and time (nothing else) as a comment on GitHub Issue #1. It skips quietly if the secrets are missing or GitHub is unreachable.
- **"How I found this."** Under each answer, an expandable panel shows the agent's actual search query and the passages it received.
- **`check_search.py`** shows what the search finds for each test question (scores, which search found it, whether it was handed to the model), without calling the AI model. `python check_search.py "your question"` tests one question. It needs the embedding and reranker models, so run it in Codespaces.
- **Building the index.** `build_index.py` updates `storage/` from `data/`, processing only new, changed, moved, or removed documents; it keeps each file's fingerprint in `storage/build_manifest.json` (`--full` rebuilds everything). Its embedding model and chunk settings come from `search.py`. Build in Codespaces and commit `storage/`, rather than letting Streamlit rebuild on every restart.
- **Adding documents (routine):** put files in the right folder of `data/` (`official/` or `meetings/`) (or run an import script) → `python build_index.py` → commit and push `data`, `sources.json`, and `storage`.
- **Codespaces.** No custom setup file (`.devcontainer` was removed again Nov 3 after it reappeared), so GitHub uses its default image, which starts quickly. Install: `pip install torch --index-url https://download.pytorch.org/whl/cpu`, then `pip install -r requirements.txt`. Stop the codespace when done.
- **Git habit.** Run `git pull` before starting work in Codespaces and again before pushing. If a push is rejected as "behind," run `git pull --rebase`, then `git push`.
- **Secrets (Streamlit → Settings → Secrets):** `groq_api`; optional `openrouter_api` and `llm_model`; for the gap log, `github_token` (fine-grained, Issues read/write on this repo only; renew before it expires) and `gap_issue_number`.

## Checking against the Humanity AI proposal

### Already meets the proposal
- **Open models only (Q20).** The proposal says "open-weight and/or open-source models only." gpt-oss-120b is open-weight, so we comply. OLMo would go further (fully open), but the proposal doesn't require that. The embedding model and reranker are open models too.
- **Uses local information (Q22).** The app searches meeting minutes, library policy, library and city web pages, and a staff FAQ. (Events wait for the WhoFi RSS feed.)
- **Residents can check accuracy (Q23).** Answers cite their sources with links, and "How I found this" shows exactly what the assistant searched for and read. Sticking to official, public, citable sources (including a public staff FAQ) keeps that true.
- **Input → action → feedback, in miniature (Q22).** Patron questions → gap log/FAQ counts → content added or a case made to the website team.
- **Built from open-source parts that other libraries can reuse** (Q22: "an open-source tool available to other libraries"). General tools (trafilatura, heading-aware chunking, hybrid search) rather than rules tuned to North Liberty's website template; documented in the Implementation Guide.
- **Partnership with local leaders (Q22/Q23).** Working with the city clerk's office on meeting data access (CivicClerk) is an early example of the city partnership the proposal relies on.

### Where we differ (and how to close the gap)
1. **The code isn't legally open source yet.** The repo is public but has no license file. *Fix:* add an open-source license once ownership is confirmed (see License notes below).
2. **It's built for one library.** "North Liberty" is written into the code and prompt. The proposal says each community owns its own tool. *Fix:* settings file. Planned for a future phase.
3. **It answers questions; the proposal's tool makes sense of resident input.** The proposal's tool reports themes in residents' responses (audio transcripts, Pol.is), combines them with local information, produces a report for the council, and shows residents how their input was used. The current app only answers questions about documents. This is the biggest gap, and it's expected at the prototype stage. Jigsaw's Sensemaker (below) is a candidate for the theming part.
4. **No feedback loop yet.** There's no way yet to record the council's response or show residents how their input was used.

### Things to consider (not differences)
- **Questions go to a commercial host (Groq).** The proposal doesn't forbid this, but once the tool handles resident input, privacy matters more. Options: a public-interest host such as Public AI, or the offline setup below.
- **Free-tier cap.** About 8,000 tokens per minute, roughly one question a minute. Fine for testing, not for ten communities.
- **Resident input and patron questions must stay out of the public repo.** See Privacy above.
- **Ready to share broadly?** Library content is public record and the code is meant to be open, so access isn't a concern. The real question is whether it's tested enough.
- **Other communities will use different vendor platforms** (meeting portals, event calendars). The packaged tool should make it easy to plug in whatever official feeds each community has.

## Sensemaker (Jigsaw) — candidate for the theming step

Checked Nov 2, 2026 ([repo](https://github.com/Jigsaw-Code/sensemaking-tools)).

- **What it does:** a command-line pipeline that turns a pile of free-text responses into topics, representative quotes, summaries, and an interactive report. This matches the proposal's "report themes and connections in responses" (Q22).
- **It's a separate tool, not part of the chat app.** It runs as a batch job (input file in, report out), e.g., in Codespaces.
- **Input:** a CSV with two columns, `participant_id` and `survey_text`. Audio transcripts and Pol.is comments would each need converting to that shape. The current version doesn't use Pol.is agree/disagree votes.
- **Needs:** Python 3, plus Node.js for the interactive report step.
- **License:** Apache 2.0, compatible with our plans.
- **Not actively maintained.** Jigsaw offers it as a reference and starting point, not a supported product.

**⚠️ Divergence risk:** Sensemaker uses **Google Gemini by default, which is not open-weight**. Using the default would break proposal Q20. To stay compliant, it must be pointed at an open-weight model through its "OpenAI API compatible" setting, for example gpt-oss-120b on Groq:
- `MODEL_ENDPOINT_TYPE=openai_api_compatible`
- `OPENAI_API_ENDPOINT_URL=https://api.groq.com/openai/v1`
- `OPENAI_API_ENDPOINT_KEY=<Groq key>`
- `--model_name openai/gpt-oss-120b`

Skip the optional moderation step, which uses Google Cloud.

**Cautions:**
- Jigsaw notes open models may struggle with the most complex steps (e.g., "Simulated Juries"). Start with topic discovery only.
- Groq's free-tier cap is far below Sensemaker's default of 20 calls at once. Lower it with `-c 1` or `-c 2`.
- Test with sample or public data first, not real resident input.

## License notes

- **Who owns the code?** Code written as part of a library job may belong to the library or city rather than to Nick. Confirm with a supervisor (or the city) before adding a license.
- **The license covers the code, not the documents.** The `data/` folder (meeting transcripts, policy manual, web pages, staff FAQ) and the `storage/` index keep their own terms. State this in the README.
- **Hard to take back.** Once code is released under an open license, copies already out there keep that license.
- **Dependencies are compatible** with an MIT or Apache 2.0 license for the code. Note: `recurring-ical-events` (events tool) is LGPL 3.0, which allows use as a library by MIT/Apache code without changing the code's license. Also: `html2text` (import script only) is GPL 3.0 and PyMuPDF is AGPL/commercial dual-licensed; check whether that matters for how the package is distributed.
- **Choice:** MIT (simplest) or Apache 2.0 (adds patent protection). Check whether ARSL or the funder has a preference.

## Future need: offline version

**Goal:** an assistant that works with no internet connection, so no data leaves the building.

**What it would take:**
- **Run the app on a local machine** instead of Streamlit Cloud.
- **Serve the model locally** with Ollama, using an open model such as OLMo.
- **Search already works offline.** The embedding model, reranker, documents, and index are all stored with the app (models download once, then are cached).
- **Code change is small:** add Ollama as a third model option, switched on the same way as OpenRouter.

**The real obstacle is hardware.** On Nick's computer each answer took 20–40 seconds. A usable setup needs a machine with a decent graphics card or an Apple Silicon Mac.

**Proposal angle:** small and rural libraries often have limited budgets and connectivity, so an offline option on modest library hardware fits the proposal's audience well.

**Lesson from earlier testing:** small models struggle with tool calling. Test any local model's ability to call the search tool before choosing it.

## Decisions log

- **Oct 30, 2026:** Left Lightning AI. GitHub now holds the code and Streamlit Cloud runs the app. Repo flattened and SSH key removed.
- **Oct 30, 2026:** Fixed two deployment bugs: the secret was misspelled, and the agent had no running event loop. App is working.
- **Oct 30, 2026:** Added the OLMo/OpenRouter option, and the app now shows the active model on screen.
- **Oct 30, 2026:** Decided to keep Groq (gpt-oss-120b) for now. It meets the proposal's open-weight requirement. Offline use is a future goal.
- **Oct 30, 2026:** Set the roadmap: Nick tests alone first, then library staff (milestone 1). Making it copyable for other libraries is a future phase. Resident input will come from audio transcripts and Pol.is.
- **Oct 30, 2026:** Nick added source references to answers (the `friendly_source` helper).
- **Oct 30, 2026:** Codespaces kept freezing while downloading custom setup images. Removed the repo's setup folder so GitHub uses its default image.
- **Nov 2, 2026:** `webimport.py` now records each page's title and web address in `sources.json` automatically. First catalog created.
- **Nov 2, 2026:** Looked into Jigsaw's Sensemaker for the theming step. Must be configured for an open-weight model (not its Gemini default) to meet Q20.
- **Nov 2, 2026:** Added `build_index.py` so the index is built in Codespaces and committed, instead of rebuilt by Streamlit on every restart.
- **Nov 2, 2026:** WhoFi calendar page can't be imported (built with JavaScript; crawling discouraged). Plan: read WhoFi's RSS feed live through a second agent tool. RSS needs approval, so the events tool is on the future list; no temporary version.
- **Nov 2, 2026:** Keeping gpt-oss-120b for now. Model comparison planned for after the search fix, using the test set.
- **Nov 2, 2026:** Baseline test run of Nick's 10 questions: 3 ✅, 5 ⚠️, 2 ❌. Quick fixes (dollar signs, today's date, "not found isn't no") brought it to 6 ✅, 3 ⚠️, 1 ❌.
- **Nov 2, 2026:** Gap log added: unanswered questions go to GitHub Issue #1 (question, date, time only).
- **Nov 2, 2026:** Project principle set: avoid temporary fixes; wait for a good one.
- **Nov 2, 2026:** Decided on a staff-maintained Library Services FAQ (public, citable on GitHub), plus counting how often answers use it, as data for the website team.
- **Nov 3, 2026:** Catalog fallback fixed; FAQ indexed; stronger "not found" wording applied; `.devcontainer` removed again; `check_search.py` added. Measured search scores: a cutoff alone won't work, and website menus polluted results.
- **Nov 3, 2026:** For cleaning web pages, chose trafilatura (general, works on any site, open source) over a hand-written rule tuned to the library/city site template.
- **Nov 4, 2026:** Project goal added: package for other communities; started the Implementation Guide.
- **Nov 4, 2026:** trafilatura dropped calendar event titles; added `WHOLE_PAGE_URLS` so listing pages are saved whole. Considered an automatic "kept %" flag; not needed for now.
- **Nov 4, 2026:** Tested two rerankers: bge-reranker-base judged best but ~28 s per question (too slow); MiniLM fast but less accurate. Decision deferred. Tested keyword (BM25) search: found passages meaning search missed.
- **Nov 4, 2026:** Plan revised: heading-aware chunks → hybrid search → reranker decision → app search rewrite → embedding upgrade experiment. Chosen because these fixes are model-independent and carry over to other libraries' setups.
- **Nov 4, 2026:** Heading-aware chunking tested by Nick: trustees chunk now #2 for "Who is on the library board?" "Next board meeting" judged a source problem (no official calendar of upcoming meeting dates), not a search problem.
- **Nov 4, 2026:** City meetings are published through a CivicClerk portal (JavaScript app; undocumented data feed). Nick subscribed to its notifications to look for usable links; otherwise parked alongside the WhoFi RSS item, pending an official feed or permission from the city clerk's office.
- **Nov 4, 2026:** Merged PR #2 (hybrid search, MiniLM reranker with a −7.0 cutoff, passages handed to the model with source labels) and PR #3 ("How I found this" panel). Nick fixed the date rule in the prompt.
- **Nov 4, 2026:** Full baseline, 2 runs each: 5 ✅, 3 ⚠️, 2 ❌, with the same score on both runs for every question. Q1 gave a confident wrong date from another board's transcript. Proposed next: staff FAQ changes, then separating meeting transcripts from official documents (revised Nov 10).
- **Nov 10, 2026:** Nick's rule: the staff FAQ holds only information that exists nowhere else (notary). Fax and study rooms stay with their official documents, so they're always answered from the maintained source. Q4 becomes a search fix (separate transcripts, source line); Q8 becomes a source fix (fax is mentioned only inside the Proctoring policy).
- **Nov 13, 2026:** Found that the assistant rewrites each question into its own search query and pads it ("notary services North Liberty Library"). The reranker then favors passages full of the library's name, so the FAQ dropped out of the top 10 and every score turned positive (breaking the not-found cutoff). Fixed with the search tool's description: short queries from the key words; keep department and board names; never add "North Liberty." Notary now answered correctly. If the instruction doesn't hold, a backstop in `search.py` would strip the place name (a settings-file entry for other libraries).
- **Nov 13, 2026:** The December 2025 policy manual said four reservations (p. 20, item K); the Room Reservations page said "four (3)." Nick fixed the page and uploaded the November 2026 manual, which says three and adds one reservation per day. Kept as PDF (not Word) so citations keep page numbers.
- **Nov 13, 2026:** Added a driver's license FAQ entry ("No, the kiosk is gone") for a commonly asked, discontinued service with no official page.
- **Nov 13, 2026:** Prompt line added: no citation marks in the answer; the "Sources:" list is the only citation. Confirmed working.
- **Nov 13, 2026:** Nick's rule: when it's unclear which department a question is about, the assistant should ask. Planned after department labels and conversation memory.
- **Nov 13, 2026:** Found the app doesn't reload an index-only push (cached in memory). Fix planned; reboot the app after rebuilds until then.
- **Nov 16, 2026:** Merged PR #4: two collections, "official" and "meetings" (by the `video_` file prefix), each with its own search tool; no rebuild needed. Codespaces check: "library board meeting" put the trustees chunk ("usually meets the third Monday") at #1, with no transcripts. Pool questions routed to meeting records; notary, printing, study rooms unchanged. Also merged: automatic reload when a new index is pushed.
- **Nov 16, 2026:** The assistant then searched "board meeting schedule", dropping "library", and found nothing (the "don't add words" rule made it strip a word that mattered). Fixed by adding example queries to both tool descriptions ("When does the library board meet?" → "library board meeting"). Examples steer the model more reliably than rules. Nick corrected the stated reason: not every document names the town; the point is that the town's name doesn't narrow anything.
- **Nov 16, 2026:** Nick raised community history (from before the town was named North Liberty). Plan: its own collection whose search keeps place names, plus a place-names reference document. Added to future tasks.
- **Nov 17, 2026:** Merged interface styling (PR #6: theme file with light and dark colors at WCAG AA contrast, welcome screen, example questions; requires Streamlit 1.67+).
- **Nov 17, 2026:** Rebuilt with the source line. Not-found questions score about −11 (cutoff −7); notary 8.63 with the next passage at −10.13. Side effect found: policy manual chunks labeled "Library" twice outranked the trustees section (labeled "City of North Liberty"), which fell to #5 for "library board meeting." Fixed with section-level departments (PR #7): a section whose heading names a board gets that board as its department. Trustees section back to #2; "parks commission" #1 at 7.03.
- **Nov 17, 2026:** Planned the document "front door": folders as collections and incremental builds, one import script with an inbox, automatic builds with GitHub Actions (warnings and a build report, no automatic moving), then converters and the settings file. Nick: the import script should handle placement for the librarian.
- **Nov 17, 2026:** Building and testing moves to Claude Code in the Codespace; planning stays in the claude.ai Project. Project docs copied into the repo's `docs/` folder.
- **Nov 17, 2026:** Front door step 1 built (branch `folder-collections`). Each folder in `data/` is a collection (`official/`, `meetings/`); the `video_` file-name rule is gone (the prefix still gives YouTube links). `build_index.py` keeps a fingerprint of each document (its contents plus its folder, title, and department) in `storage/build_manifest.json` and processes only what changed; a change to the embedding model, chunk sizes, or department rules rebuilds everything on its own. Tested on Windows: full build 1,201 chunks in about 3.5 minutes; an FAQ edit, a move between folders, and a removal each took about 20 seconds (mostly loading the models), and `check_search.py` results were identical to the old index for every test question in both collections. Found along the way: on Windows the file reader kept Windows line breaks in the text, which changed 126 chunks; the build now reads every file with plain line breaks, so Windows and the Codespace build the same index. The app still has two hand-written search tools; a third collection (city code) gets its tool and description when it arrives in step 2. Old scripts `moredecai.py` and `tests.py` still read `data/` directly and no longer work; candidates for removal.
- **Nov 18, 2026:** Front door step 2 split in two (Nick): 2a the intake script, 2b the city code (Chapter 22 first; test all chapters later). Nick kept `youtube-transcript-api` for now, flagged as a divergence: it reads YouTube's captions through an undocumented route, against the "no undocumented vendor feeds" rule. Lasting fix: the YouTube Data API's captions download, which needs the city's channel owner to sign in; to raise with the city's communications staff.
- **Nov 18, 2026:** Built `intake.py` (step 2a, branch `import-inbox`), replacing `webimport.py`, `youtubeimport.py`, `youtubeimport2.py`, and `pdfimport.py`. Drop files in `inbox/` or add addresses to `inbox/links.txt`; YouTube links go to meetings, other links and files to official, transcript-looking text files to meetings, and `inbox/<folder>/` overrides the guess. Each document gets a `sources.json` entry; `inbox/REPORT.md` lists what went where and what to check. The URL list now lives in `sources.json` (`"via": "web"`, and `"whole_page": true` replacing `WHOLE_PAGE_URLS`); `--refresh` re-downloads them all. New: a robots.txt check before every download, with any Content-Signal line shown in the report. Tests: `--refresh` saved the 9 allowed pages byte-for-byte the same as `webimport.py`; a re-imported transcript matched the existing file and kept its date; a full test inbox (new page, video, PDF, Word file, transcript, folder override, unknown folder, duplicate name) filed and flagged everything correctly, and the build processed just those documents. Testing caught a dangerous case, now blocked: a dropped file named like a web page (`web_0.txt`) replaced the page. Only documents that came in as files can be replaced by a file of the same name. Word, PowerPoint, and Excel wait for the converters (step 4). Not carried over: `youtubeimport.py`'s "every video on the channel since a date" mode; links are added one at a time (GitHub Actions in step 3 could watch the channel).
- **Nov 25, 2026:** Added a staff FAQ entry on the Harm Reduction Vending Machine, from Nick's staff note: replacement items are in the tall Rubbermaid cupboard in Jen's office; staff may check it when the machine is out of something and email Andrew what they took; Andrew restocks and tracks inventory; use is tracked and shared with Johnson County Public Health. The machine isn't mentioned in any other document, so the FAQ is its one home. `check_search.py`: "harm reduction vending machine" 7.72, "vending machine out of stock" 7.02, "vending machine restock" 4.59, "HRVM" 2.16, each #1 with nothing else above the cutoff; not-found questions unchanged (about -11). The entry names staff and a supply location in a public file; see the open question in "Next up" if that should change before public use.
- **Nov 25, 2026:** Fixed the staff FAQ's web address in `sources.json`: it still pointed to `data/` after the file moved to `data/official/` in PR #10, so answers citing the FAQ linked to a GitHub 404. No rebuild needed (web addresses aren't part of a document's fingerprint; the app reads them from `sources.json`).
- **Nov 25, 2026:** Removed the WhoFi calendar snapshot (`web_8.txt` and its `sources.json` entry). WhoFi's robots.txt blocks every automated tool except the ones it names (Google, social media link previews), so the copy had been downloaded against the site's rules, and "respect robots.txt" doesn't bend. The snapshot still covered Nov 13 to Dec 13, so event questions lose their answers now: `check_search.py` "storytime" now finds only the StoryWalk page, "English as a second language class" finds nothing, and "upcoming events" finds only the policy manual's private-events passage. Language classes (Mango, LingQ), notary, and the not-found questions are unchanged. Test set updated: Q3 is a source gap and Q10 partial until the RSS events tool; Q2's right answer no longer includes the ESL class. Nick asked the director to request the RSS feed and permission from WhoFi. To watch in the app: "storytime" mustn't be answered with StoryWalk, and "upcoming events" mustn't be answered with room rentals.
- **Nov 25, 2026:** Front door step 2b, the city code (branch `city-code`). New `city_code.py` splits a code of ordinances (Iowa Codification layout: a contents list of `CHAPTER N - TITLE` lines, then each chapter's `CHAPTER N` line, its title, a two-column section list, and `NN.NN TITLE.` sections) into one file per chapter, with a `##` heading per section, so each section is its own chunk and answers can cite "§22.03." It uses the contents list for full chapter titles, drops each chapter's section list, joins the 4 section titles that wrap onto two lines, accepts the `***** CHAPTER 160` marking, and skips repealed and reserved chapters. `intake.py` recognizes the layout, files chapters in `data/city_code/` (department: the city), keeps the full text in `sources_raw/city_code/`, and takes `--chapters 22` (or `22,23`, `20-26`); with nothing in the inbox it uses the saved text, so chapters can be added later. The app gets a third tool, `search_city_code` (city law and boards' legal powers; patron rules stay with the policy manual), and the prompt says when to use it. Filed Chapter 22 only (Nick's plan): 12 chunks. `check_search.py --city_code`: "library board powers duties" → §22.07 at 7.67; "library trustees terms" → §22.03 and §22.06; "Can the library board hire the director?" → §22.07; telescope and notary find nothing. Official and meetings results identical to `main`. **All-chapters preview** (throwaway copy): 107 chapters (7 repealed or reserved skipped), 993 sections, 1,505 chunks, built in 110 seconds (only the new chapters embedded); vector file 11 MB → 25 MB. Chapter 22 still wins for library board questions, and other subjects land in the right chapters (fireworks → Ch. 41, dogs → Ch. 47, 56, 57). The code file has two damaged characters (broken "†" footnote marks), read as replacement characters. `inbox/REPORT.md` is now git-ignored (rewritten every run). Test set: new Q11, "What powers does the library board have?"
- **Nov 25, 2026:** Nick asked whether the city code intake works for other communities' codes. Answer: it knows the Iowa Codification layout (shared by many Iowa cities), not other publishers'. Added a safeguard: a file that calls itself a code ("Code of Ordinances", "Municipal Code", "City Code"… near the top) but isn't in a known layout is held in the inbox with instructions (move it to `inbox/city_code/` to file it unsplit, or `inbox/official/` if it isn't a code), so it can't land in `official/` as one huge document. Meeting transcripts are exempt (council meetings mention the code). Patterns for other publishers planned for step 4's settings file, built against real sample codes.
- **Nov 25, 2026:** Testing the safeguard caught a bug, now fixed: dropping a second copy of the code saved both copies in `sources_raw/city_code/`, so a later `--chapters` run could have refiled chapters from the older copy. Now a new code from the inbox replaces the earlier saved copy (it stays in git history), and the report says so. Tested: a "newer" copy replaced the saved one, and a later `--chapters 22-23` run kept its wording. Also tested: a Municode-style sample is held in the inbox; in `inbox/city_code/` it's filed unsplit with a note; in `inbox/official/` it's filed as official; no existing document trips the check. Local testing now uses a Python 3.12 environment in `%LOCALAPPDATA%\library-assistant\venv312` (the earlier one, in a temporary folder, was partly deleted by a cleanup).
- **Nov 25, 2026:** Nick found the assistant no longer knew the library's hours: they were in every page's footer, which the Nov 4 cleanup (trafilatura keeps main content) dropped, along with the address and phone. Nick added the hours and contact pages to `inbox/links.txt`. The Contact page (`northlibertylibrary.org/contact/`) came out clean (address, phone, hours by day) and was filed, titled "Contact, Hours, and Location." The bare Hours page (`/about/hours` → `/announcement/hours/`) was dropped: it's so short that trafilatura kept the site menu instead of the content, and its hours duplicate the Contact page's. `check_search.py`: "library hours" → Hours section at 8.38 (was the policy manual's mission statement, 2.30); "library address" → 2.81; "library phone number" → 4.69; "open Sunday" → −3.27 (weak but found; the page says "Sunday: 1 p.m. – 4 p.m."); not-found questions unchanged. Two `intake.py` fixes found while doing it: the catalog now stores a page's final address after redirects (both links redirected, one from `http://`), and `--refresh` keeps titles edited by hand. Also noticed: the city's Boards & Commissions page (`web_9`) has changed since it was last imported; refresh it separately.
- **Dec 1, 2026:** Building moves back to the claude.ai Project chat (Nick's preference); Claude Code had built front door steps 1–2b. Nick runs builds and search checks in the Codespace.
- **Dec 3, 2026:** WhoFi gave permission (via the director) to fetch the library calendar's iCal feed automatically. Built `events.py` and the `get_upcoming_events` tool (branch `events-calendar`): reads the feed live (cached an hour), expands repeating events, groups by title, never puts events in the search index. Tested on a sample calendar (repeating storytime with a skipped week, a UTC time, an all-day closure, a cancelled event, HTML in a description, an unreachable feed); the real feed was checked with `python events.py` in the Codespace (Dec 4) and the output tidied for WhoFi's format (see "Events calendar"). New packages: `icalendar` (BSD) and `recurring-ical-events` (LGPL 3.0).
- **Dec 4, 2026:** Merged PR #17 (live event calendar). Spot check (Nick): storytime, kids' programs, ESL, and "this weekend" questions looked good.
- **Dec 4, 2026:** Nick: the work is a learning project and he makes the code changes himself; Claude explains and gives exact edits, then reviews. Added to the claude.ai Project instructions (and `CLAUDE.md`, removed Dec 14) (Nick's first edit under the new rule). Claude may still update the docs when Nick asks.
- **Dec 4, 2026:** Answers were too terse. Nick rewrote the prompt's tone paragraph ("the way a friendly librarian talks at the desk: warm, conversational, and brief"), softened the not-found rule and its telescope example, and kept the exact opening "I couldn't find anything about" (the gap log looks for it). Lesson: describe the voice you want, with limits ("don't gush"), rather than only what to avoid; the model copies the example's tone. Also hit a git snag: the Codespace's main was weeks behind GitHub, so the first pull reported "divergent branches"; `git pull --rebase` put Nick's commit on top. Habit: `git pull` at the start of every session (and `git config pull.rebase true`).
- **Dec 4, 2026:** City Code Chapter 22 tested in the app: the library board questions looked good (Nick). `check_search.py --city_code "library board powers"`: 22.07 Powers and Duties #1 at 6.90 (next 2.15); all five passages handed to the model were Chapter 22 sections.
- **Dec 4, 2026:** Nick: the library's and city's websites are public record and fine to use, which settles the library site's content-signal question.
- **Dec 4, 2026:** Nick spotted that Chapter 22 was labeled "City of North Liberty" though it's about the library, which would have blurred every future chapter into "City." Decided: a department is what a document is about, not who issued it. Nick's edits: a last-in-line `\blibrary\b` → "Library" rule in `sources.py`, `intake.py` no longer stamps code chapters "City," and Chapter 22's `sources.json` entry lost its hand-set department and gained its web address. Full rebuild (department rules are part of the build's settings fingerprint). Chapter 22's chunks are now "Library" and, for 22.03, "Library Board of Trustees."
- **Dec 14, 2026:** Warmer tone tested (Nick): good. Nick revised the notary FAQ entry to say the library has several notaries (commit d39b1c5); it reaches the app with the next rebuild.
- **Dec 14, 2026:** Nick: copying sources in by hand propagates old information. Adopted the rule that every source is read live, refreshed automatically from its official home, or is the official home itself; hand-uploaded copies only when there's no online home, always dated. Priorities added to "Next up": scheduled refresh with GitHub Actions first, then "as of" dates in answers, the policy manual from its official link, the clerk conversation about the live city code, and automatic meeting imports. City code Block A (chapters 15–21, 23–26) continues first, since the code changes least often.
- **Dec 14, 2026:** City code Block A filed and built (chapters 15–21, 23–26), with a fallback link to the city's Codes & Ordinances page for chapters without their own (Nick's edits to `sources.py`). The search checker takes a collection's folder name: `--city_code`, not `--code`.
- **Dec 14, 2026:** "What does the parks commission do?" searched only the web pages (the prompt sent "what a board is legally allowed to do" to the city code, and "do" didn't sound legal). Nick's prompt edit: questions about a board, commission, or official use both `search_documents` and `search_city_code`.
- **Dec 14, 2026:** Nick removed `CLAUDE.md`: it was written for Claude Code, and the claude.ai Project instructions are the one home for how we work now.
- **Dec 14, 2026:** Planned (parked for later): always-on hosting, a SharePoint staff page, a staff collection with the orientation material and the Opening and Closing Procedures, and public and staff apps from the same code. See "Before staff testing."
- **Dec 14, 2026:** City code Block A tested in the app after the routing edit (parks commission, mayor veto, city clerk appointment, parks commission meeting time): good (Nick). Block A done.
- **Dec 15, 2026:** Scheduled refresh done (Nick built `.github/workflows/refresh.yml`). First manual run: all 10 web pages downloaded fine from GitHub's computers; one had changed (Boards & Commissions); the build redid only that page (10 chunks) in seconds; the run took about 1.5 minutes. With saving on, the robot's first commit removed the Cemetery Board section the city had taken off its page. Weekly schedule: Mondays 3 AM Central.
- **Dec 15, 2026:** Nick: add local history from the library's archive.org collection, high on the list, with a regular check for new items. Plan in "Next up"; inventory of the collection first.
