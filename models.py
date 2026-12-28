"""Which AI model writes the answers and reports: one place, shared by app.py
and report.py, so they always use the same model.

Keys are read with the get_secret function each script passes in (Streamlit
secrets in the app; environment variables, such as Codespaces secrets, in
report.py), so this file never touches a key itself.
"""

# Fully open model (open weights, training data, and code) from Ai2, served via OpenRouter.
OPEN_MODEL = "allenai/olmo-3.1-32b-instruct"
GROQ_MODEL = "openai/gpt-oss-120b"   # open-weight (Apache 2.0)


def pick_llm(get_secret, context_window=8000, max_tokens=None):
    """Return (label, llm). Uses the fully open OLMo model if an OpenRouter key is
    set; otherwise Groq. context_window: how much the model may read at once
    (reports read more than chat answers). max_tokens: the longest reply, or None
    for the host's default (reports set it, since they're longer than answers)."""
    openrouter_key = get_secret("openrouter_api")
    if openrouter_key:
        from llama_index.llms.openrouter import OpenRouter
        model = get_secret("llm_model") or OPEN_MODEL
        return f"{model} (via OpenRouter)", OpenRouter(
            api_key=openrouter_key,
            model=model,
            is_function_calling_model=True,
            context_window=max(context_window, 65536),
            max_tokens=max_tokens or 2048,
            timeout=360.0,
        )

    groq_key = get_secret("groq_api")
    if not groq_key:
        raise ValueError("No model key found. Add openrouter_api or groq_api "
                         "(Streamlit: App settings → Secrets; Codespaces: GitHub → Settings → "
                         "Codespaces → Secrets).")
    from llama_index.llms.groq import Groq
    extra = {"max_tokens": max_tokens} if max_tokens else {}
    return f"{GROQ_MODEL} (via Groq)", Groq(
        api_key=groq_key,
        model=GROQ_MODEL,
        request_timeout=360.0,
        context_window=context_window,
        **extra,
    )