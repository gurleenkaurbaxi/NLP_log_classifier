import os, re, time, requests
from dotenv import load_dotenv

load_dotenv()
_GEMINI_KEY = os.environ.get("GEMINI_API_KEY")
_GROQ_KEY   = os.environ.get("GROQ_API_KEY")

_GEMINI_URL = (
    "https://generativelanguage.googleapis.com/v1beta/models"
    "/gemini-flash-latest:generateContent"
)
_GROQ_URL = "https://api.groq.com/openai/v1/chat/completions"

_CANONICAL = {
    "workflow error":      "Workflow Error",
    "deprecation warning": "Deprecation Warning",
    "unclassified":        "Unclassified",
}

_PROMPT = """Classify the log message into exactly one of these categories:
- Workflow Error
- Deprecation Warning
- Unclassified

Reply with only the category name inside <category> </category> tags.
Log message: {log_msg}"""


def _normalize(raw: str) -> str:
    label = re.sub(r'^\s*\(?\d+\)?\s*', '', raw)
    label = label.split('\n')[0].strip()
    return _CANONICAL.get(label.lower(), "Unclassified")


def _classify_groq(log_msg: str) -> str:
    resp = requests.post(
        _GROQ_URL,
        headers={"Authorization": f"Bearer {_GROQ_KEY}", "Content-Type": "application/json"},
        json={
            "model": "llama-3.3-70b-versatile",
            "messages": [{"role": "user", "content": _PROMPT.format(log_msg=log_msg)}],
            "max_tokens": 50,
        },
        timeout=15,
    )
    resp.raise_for_status()
    content = resp.json()["choices"][0]["message"]["content"]
    match = re.search(r'<category>(.*?)</category>', content, flags=re.DOTALL)
    return _normalize(match.group(1)) if match else "Unclassified"


def classify_with_llm(log_msg, _retries=3, _backoff=2.0):
    payload = {"contents": [{"parts": [{"text": _PROMPT.format(log_msg=log_msg)}]}]}
    headers = {"Content-Type": "application/json", "X-goog-api-key": _GEMINI_KEY}

    for attempt in range(_retries):
        try:
            resp = requests.post(_GEMINI_URL, json=payload, headers=headers, timeout=15)
            resp.raise_for_status()
            content = resp.json()["candidates"][0]["content"]["parts"][0]["text"]
            match = re.search(r'<category>(.*?)</category>', content, flags=re.DOTALL)
            return _normalize(match.group(1)) if match else "Unclassified"
        except requests.exceptions.HTTPError as e:
            # Quota exhausted or service unavailable — switch to Groq immediately
            if e.response is not None and e.response.status_code in (429, 503):
                try:
                    return _classify_groq(log_msg)
                except Exception:
                    return "Unclassified"
            if attempt == _retries - 1:
                return "Unclassified"
            time.sleep(_backoff * (2 ** attempt))
        except Exception:
            if attempt == _retries - 1:
                return "Unclassified"
            time.sleep(_backoff * (2 ** attempt))


if __name__ == "__main__":
    print(classify_with_llm(
        "Case escalation for ticket ID 7324 failed because the assigned support agent is no longer active."))
    print(classify_with_llm(
        "The 'ReportGenerator' module will be retired in version 4.0. Please migrate to 'AdvancedAnalyticsSuite' by Dec 2025"))
    print(classify_with_llm("System reboot initiated by user 12345."))
