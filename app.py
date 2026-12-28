import logging
logging.basicConfig(level=logging.WARNING)
logging.getLogger("httpx").setLevel(logging.WARNING)
logging.getLogger("httpcore").setLevel(logging.WARNING)
logging.getLogger("huggingface_hub").setLevel(logging.WARNING)
logging.getLogger("llama_index").setLevel(logging.WARNING)

import os
import json
import asyncio
import threading
import streamlit as st
import requests
from datetime import datetime
from zoneinfo import ZoneInfo
from llama_index.core.llms import ChatMessage
from llama_index.core import Settings, StorageContext, load_index_from_storage
from llama_index.core.agent.workflow import AgentWorkflow, ToolCallResult
from llama_index.embeddings.huggingface import HuggingFaceEmbedding
from search import EMBED_MODEL, HybridSearch, make_reranker   # shared search settings (see search.py)
from sources import friendly_source   # readable source labels (see sources.py)
import events                         # upcoming programs, read live from the library's calendar (see events.py)
from llama_index.llms.groq import Groq
from llama_index.llms.openrouter import OpenRouter

PERSIST_DIR = "./storage"

# ---------------------------------------------------------------------------
# What visitors see. All the wording lives here so it's easy to change, and
# so other libraries have one place to edit (a settings file is planned).
# Colors and fonts are in .streamlit/config.toml, not here.
# ---------------------------------------------------------------------------
APP_NAME = "MordecAI"
APP_TAGLINE = "Library & City Info Assistant"
APP_VERSION = "v0.1"
LIBRARY_NAME = "North Liberty Library"
REPO_URL = "https://github.com/nshimmin/library-asist"

INTRO = "Ask about library policies, services, events, and city meetings."
PROTOTYPE_NOTE = (f"Prototype {APP_VERSION}. Answers can be wrong, so check the sources "
                  "under each answer or ask library staff.")
# Shown only when the gap log is switched on (see log_gap), so the notice is
# only ever shown when it's true.
PRIVACY_NOTE = ("If I can't answer, your question (no names) is saved so staff can improve "
                "the library's information. Please don't include personal details.")

# Clickable starter questions. Pick ones the assistant answers reliably.
# Keep this short: a long list pushes the page taller than a phone screen.
EXAMPLE_QUESTIONS = [
    "Can I get something notarized?",
    "How much does it cost to print?",
    "Who is on the library board?",
    "What did the city council say about the pool?",
]

ASSISTANT_AVATAR = ":material/menu_book:"
USER_AVATAR = ":material/person:"

# Must be the first Streamlit command in the script.
st.set_page_config(
    page_title=f"{APP_NAME} | {LIBRARY_NAME}",
    page_icon="📚",
    layout="centered",
)


def get_secret(name: str):
    """Read a value from Streamlit secrets, falling back to an environment variable."""
    try:
        value = st.secrets.get(name)
    except Exception:
        value = None
    return value or os.environ.get(name)

GAP_PHRASE = "couldn't find anything"

def log_gap(question: str) -> None:
    """Add an unanswered question to the GitHub Issue. Logs only the question and time."""
    token = get_secret("github_token")
    issue = get_secret("gap_issue_number")
    if not token or not issue:
        return  # gap log not set up, so skip quietly
    when = datetime.now(ZoneInfo("America/Chicago")).strftime("%b %-d, %Y, %-I:%M %p")
    try:
        requests.post(
            f"https://api.github.com/repos/nshimmin/library-asist/issues/{issue}/comments",
            headers={"Authorization": f"Bearer {token}", "Accept": "application/vnd.github+json"},
            json={"body": f"**{when}**\n> {question}"},
            timeout=10,
        )
    except Exception:
        pass  # never let the log break the chat

# Fully open model (open weights, training data, and code) from Ai2, served via OpenRouter.
OPEN_MODEL = "allenai/olmo-3.1-32b-instruct"


def pick_llm():
    """Return (label, llm). Uses the fully open OLMo model if an OpenRouter key is set; otherwise Groq."""
    openrouter_key = get_secret("openrouter_api")
    if openrouter_key:
        model = get_secret("llm_model") or OPEN_MODEL
        label = f"{model} (via OpenRouter)"
        return label, OpenRouter(
            api_key=openrouter_key,
            model=model,
            is_function_calling_model=True,
            context_window=65536,
            max_tokens=2048,
            timeout=360.0,
        )

    groq_key = get_secret("groq_api")
    if not groq_key:
        raise ValueError("No model key found. Add openrouter_api or groq_api in Streamlit Cloud: App settings → Secrets.")
    return "openai/gpt-oss-120b (via Groq)", Groq(
        api_key=groq_key,
        model="openai/gpt-oss-120b",
        request_timeout=360.0,
        context_window=8000,
    )

@st.cache_resource(max_entries=1)
def load_agent(index_version):
    """Build (or load) the index and agent once, then reuse across all user interactions."""
    Settings.embed_model = HuggingFaceEmbedding(model_name=EMBED_MODEL)

    model_label, Settings.llm = pick_llm()

    # The index is built ahead of time by build_index.py (in Codespaces) and committed.
    if not os.path.exists(os.path.join(PERSIST_DIR, "docstore.json")):
        raise FileNotFoundError("No search index found. Run build_index.py and push the storage folder.")
    index = load_index_from_storage(StorageContext.from_defaults(persist_dir=PERSIST_DIR))
    # Each collection is searched separately, so the many meeting transcripts
    # (and the long city code) can't crowd out official documents (see search.py)
    reranker = make_reranker()
    official = HybridSearch(index, "official", reranker)
    meetings = HybridSearch(index, "meetings", reranker)
    city_code = HybridSearch(index, "city_code", reranker)

    async def run_search(searcher, query):
        # The reranker takes a few seconds; run it off the main loop so other users aren't blocked
        passages = await asyncio.to_thread(searcher.search, query)
        if not passages:
            return "No relevant passages found."
        blocks = []
        for i, n in enumerate(passages, 1):
            source = friendly_source(n.node.metadata)
            blocks.append(f"[{i}] Source: {source}\n{n.node.get_content().strip()}")
        return "\n\n---\n\n".join(blocks)

    async def search_documents(query: str) -> str:
        """Search the library's and city's official documents: policies,
        services, fees, rules, room reservations, web pages, board and
        commission information, and the staff FAQ. Use this first for
        almost every question except programs and events.
        Write a short query from the key words in the question. Keep the
        name of any department, board, or program the question mentions:
        it tells the search which one. Don't add the town's name or other
        words the person didn't use: these documents are all about this
        community, so the town's name doesn't narrow the search, and extra
        words hide the best match. Examples:
          "Can I get something notarized?" -> "notary"
          "How much does printing cost?" -> "printing cost"
          "When does the library board meet?" -> "library board meeting"
          "Who is on the parks commission?" -> "parks commission"
        Returns numbered passages, each labeled with its source."""
        return await run_search(official, query)

    async def search_meeting_records(query: str) -> str:
        """Search the records of public meetings (city council, library
        board, parks and recreation, planning and zoning, and others): the
        official minutes, which record what was decided (motions, votes,
        resolutions, ordinances), and transcripts of recorded meetings, which
        show what was said. Use for questions about what was discussed,
        proposed, or decided at a meeting, or when a decision was made.
        Meeting records are not current policy and not a schedule: never use
        them for current hours, fees, rules, or upcoming dates.
        Write a short query from the key words in the question, keeping the
        name of the board or council it mentions. Don't add the town's name
        or other words the person didn't use. Examples:
          "What did the council say about the pool?" -> "city council pool"
          "Did the library board discuss e-books?" -> "library board e-books"
          "When did the council vote on the fire station?" -> "city council fire station vote"
        Returns numbered passages, each labeled with its source."""
        return await run_search(meetings, query)

    async def search_city_code(query: str) -> str:
        """Search the city's code of ordinances (city law): what the law
        says about a subject, and the legal powers and duties of the city's
        boards, commissions, and officials. Use it for questions about
        ordinances, legal requirements, or what a board is allowed to do.
        Library rules for patrons are in the policy manual
        (search_documents), not here.
        Write a short query from the key words in the question, keeping the
        name of the board, official, or subject. Examples:
          "What powers does the library board have?" -> "library board powers duties"
          "How long is a library trustee's term?" -> "library trustees terms"
          "Are fireworks allowed in town?" -> "fireworks"
        Each passage starts with its section number (e.g. 22.03); mention
        it in the answer. Returns numbered passages, each labeled with its source."""
        return await run_search(city_code, query)

    async def get_upcoming_events(days: int = 14, keyword: str = "") -> str:
        """The library's upcoming programs and events, read live from its
        event calendar: storytimes, classes (including ESL), clubs, and
        programs for kids, teens, and adults. Use it for any question about
        what's happening, when the next program is, what's offered for an
        age group, or whether a class is coming up.
        days: how far ahead to look (default 14, at most 60).
        keyword: only for one specific named program, e.g. "storytime" or
        "ESL". Leave it empty for broad questions like "programs for kids"
        or "what's happening this weekend", and pick from the full list.
        Returns events grouped by title, each with its dates and times."""
        return await asyncio.to_thread(events.upcoming_events_text, days, keyword)

    tools = [search_documents, get_upcoming_events]
    if meetings.size:   # a library with no meeting transcripts gets one tool
        tools.append(search_meeting_records)
    if city_code.size:  # nor does one without a city code
        tools.append(search_city_code)

    agent = AgentWorkflow.from_tools_or_functions(
        tools,
        llm=Settings.llm,
        system_prompt="""You are a friendly policy assistant for North Liberty
        Library, helping staff and the public understand library policies and
        city meeting content.

        Always search before answering. Use search_documents for questions
        about services, policies, rules, fees, and hours. Use
        get_upcoming_events for programs, classes, storytimes, and events:
        what's happening and when. Use
        search_meeting_records for what was said or decided at a meeting,
        and when the council or a board decided something: the minutes are
        the official record of decisions, and transcripts show the
        discussion. Use search_city_code for what city law
        says. For questions about a city board, commission, or official
        (what it does, what it can decide, how members are chosen), use
        both search_documents and search_city_code: the web pages say who
        serves and when they meet, and the code sets out their duties.
        Use more than one search whenever a question needs it. Base your
        answers only on what the searches return — never use outside general
        knowledge. Never take a date, time, fee, or rule from meeting
        records as current: they record what happened at a past meeting.

        Write the way a friendly librarian talks at the desk: warm,
        conversational, and brief. Use full sentences and contractions
        rather than clipped fragments. A small friendly touch is welcome,
        like "Good news:" or "You're welcome to drop in," but don't gush:
        no "Great question!" and not an exclamation mark in every sentence.
        Lead with the practical answer, then add detail if needed. Keep it
        to a few sentences or a short list, and avoid tables unless asked.
        
        If the searches don't return relevant information, start your answer
        with exactly: "I couldn't find anything about [topic] in our
        documents." Then, in a friendly sentence, point them to library
        staff, who can check or help find the answer. Don't say or imply the
        library doesn't offer it, and don't draw conclusions from what a list
        of services leaves out. Only say "no" when a document clearly says no.
        This rule comes before "lead with the practical answer."

        For questions about local history the searches don't answer (old
        photos, historical documents, the town's early days), follow the
        "couldn't find" rule, then also mention the library's local history
        collection: https://archive.org/details/northlibertydigitalhistory

        Example:
        Question: Can I rent a telescope?
        Answer: I couldn't find anything about telescope rentals in our
        documents. Library staff would be happy to check for you, so
        it's worth asking at the desk.

        Don't guess or fill gaps with outside knowledge.
        
        For questions about dates, use today's date (given in a separate note).
        Clearly mark any event that has already passed. For "next" or
        "upcoming" questions, check the dates in ALL the passages, ignore any
        before today, and give the earliest remaining one. Passages are not in
        date order.
        
        The search tools return numbered passages, each with its source. Use only
        the passages that actually answer the question and ignore the rest. Do not put citation marks in the answer itself: no bracketed numbers
        and no symbols like 【1】. The "Sources:" list at the end is the only
        citation.
        End every answer with "Sources:" followed by the source of each passage
        you used, one per line starting with "- ", copied exactly as given.
        Never list a source you didn't use or a search didn't return. If no
        passage answers the question, follow the "couldn't find" rule above
        and list no sources.""",
    )
    return agent, model_label

# Reload agent if new index version, keeping only the newest version on memory
index_version = os.path.getmtime(os.path.join(PERSIST_DIR, "docstore.json"))
agent, model_label = load_agent(index_version)

@st.cache_resource
def get_event_loop():
    """One long-running event loop on a background thread, shared by all users.
    The LlamaIndex agent must run inside a live loop, and reusing one loop keeps
    its connections to Groq working from question to question."""
    loop = asyncio.new_event_loop()
    threading.Thread(target=loop.run_forever, daemon=True).start()
    return loop


def ask_agent(question: str):
    """Ask the agent a question. Returns (answer, searches), where searches lists
    each search the agent ran: what it searched for and what it got back."""
    today = datetime.now(ZoneInfo("America/Chicago")).strftime("%A, %B %-d, %Y")
    date_note = ChatMessage(role="system", content=f"Today is {today}.")

    async def _run():
        handler = agent.run(user_msg=question, chat_history=[date_note])
        searches = []
        # The agent reports each step as an "event"; keep the results of its tool calls
        async for event in handler.stream_events():
            if isinstance(event, ToolCallResult):
                searches.append({"tool": event.tool_name,
                                 "query": describe_call(event.tool_name, event.tool_kwargs),
                                 "results": str(event.tool_output)})
        response = await handler
        return str(response), searches

    future = asyncio.run_coroutine_threadsafe(_run(), get_event_loop())
    return future.result(timeout=300)


SEARCH_LABELS = {"search_documents": "official documents",
                 "search_meeting_records": "meeting records",
                 "search_city_code": "the city code",
                 "get_upcoming_events": "the event calendar"}


def describe_call(tool, kwargs):
    """What a tool was asked, in words, for "How I found this"."""
    if tool == "get_upcoming_events":
        text = f"the next {kwargs.get('days') or events.DEFAULT_DAYS} days"
        return text + (f", \"{kwargs['keyword']}\"" if kwargs.get("keyword") else "")
    return kwargs.get("query", str(kwargs))


def show_searches(searches):
    """A fold-out section under an answer showing what the assistant searched for
    and the passages it was given. Useful for checking answers."""
    if not searches:
        return
    label = "search" if len(searches) == 1 else "searches"
    with st.expander(f"How I found this ({len(searches)} {label})"):
        for s in searches:
            where = SEARCH_LABELS.get(s.get("tool"), "documents")
            verb = "Checked" if s.get("tool") == "get_upcoming_events" else "Searched"
            st.markdown(f"**{verb} {where} for:** {s['query']}".replace("$", "\\$"))
            st.text(s["results"])


AVATARS = {"user": USER_AVATAR, "assistant": ASSISTANT_AVATAR}
# The privacy notice only applies when the gap log is on (see log_gap)
GAP_LOG_ON = bool(get_secret("github_token") and get_secret("gap_issue_number"))

if "messages" not in st.session_state:
    st.session_state.messages = []


def clear_chat():
    st.session_state.messages = []


# Sidebar: what this is, how to check it, and a way to wipe the screen
# (useful on a shared library computer).
with st.sidebar:
    st.header("About")
    st.write("I answer questions using the library's and the city's own documents: "
             "policies, web pages, a staff FAQ, the city code, and the minutes and recordings of public meetings. "
             "Every answer lists its sources, and “How I found this” shows exactly "
             "what I searched for and read.")
    st.caption(f"Model: {model_label}. The AI models are open-weight, and the "
               f"[code is open source]({REPO_URL}).")

st.title(APP_NAME)
st.markdown(f"**{APP_TAGLINE}.** {INTRO}")
st.caption(PROTOTYPE_NOTE)

# Starter questions, shown only until the first question is asked.
welcome = st.empty()
clicked = None
if not st.session_state.messages:
    with welcome.container():
        st.markdown("**Try asking:**")
        for i, example in enumerate(EXAMPLE_QUESTIONS):
            if st.button(example, key=f"example_{i}", icon=":material/search:"):
                clicked = example
        if GAP_LOG_ON:
            st.caption(PRIVACY_NOTE)

for message in st.session_state.messages:
    with st.chat_message(message["role"], avatar=AVATARS[message["role"]]):
        st.markdown(message["content"])
        show_searches(message.get("searches"))

if prompt := (st.chat_input("Ask a question...") or clicked):
    welcome.empty()   # hide the starter questions
    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user", avatar=USER_AVATAR):
        st.markdown(prompt)

    with st.chat_message("assistant", avatar=ASSISTANT_AVATAR):
        with st.spinner("Searching our documents..."):
            response, searches = ask_agent(prompt)
        answer = str(response).replace("$", "\\$")
        if GAP_PHRASE in answer.replace("’", "'").lower():
            log_gap(prompt)
        st.markdown(answer)
        show_searches(searches)

    st.session_state.messages.append({"role": "assistant", "content": answer, "searches": searches})

# Added last so the button shows up right after the first answer
if st.session_state.messages:
    with st.sidebar:
        st.button("Clear chat", on_click=clear_chat, icon=":material/delete:")
