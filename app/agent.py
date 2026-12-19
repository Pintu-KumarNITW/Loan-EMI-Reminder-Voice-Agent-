import os
from typing import Dict

INTENTS = {
    "payment_done": ["paid", "payment done", "already paid", "emi paid", "transferred"],
    "payment_pending": ["will pay", "pay today", "pay tomorrow", "not paid", "pending"],
    "extension_request": ["more time", "extension", "next week", "few days", "late"],
    "dispute": ["wrong amount", "not my loan", "dispute", "incorrect", "already closed"],
    "human_support": ["agent", "human", "representative", "call me", "talk to someone"],
}

def _rule_based_intent(message: str) -> str:
    text = message.lower()
    for intent, phrases in INTENTS.items():
        if any(phrase in text for phrase in phrases):
            return intent
    return "general_query"

def classify_customer_intent(message: str) -> str:
    """Use Groq when configured; otherwise use a local keyword fallback."""
    api_key = os.getenv("GROQ_API_KEY")
    if not api_key:
        return _rule_based_intent(message)
    try:
        from groq import Groq
        client = Groq(api_key=api_key)
        prompt = (
            "Classify this loan EMI reminder customer message into exactly one "
            "label: payment_done, payment_pending, extension_request, dispute, "
            "human_support, general_query. Return only the label.\n"
            f"Customer message: {message}"
        )
        result = client.chat.completions.create(
            model=os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile"),
            messages=[{"role": "user", "content": prompt}],
            temperature=0,
            max_tokens=20,
        )
        label = result.choices[0].message.content.strip().lower()
        allowed = set(INTENTS) | {"general_query"}
        return label if label in allowed else _rule_based_intent(message)
    except Exception:
        return _rule_based_intent(message)

def generate_reply(intent: str, customer_name: str = "Customer") -> str:
    replies: Dict[str, str] = {
        "payment_done": f"Thank you, {customer_name}. We have noted that you have made the EMI payment. Please allow time for it to reflect. Goodbye.",
        "payment_pending": f"Thank you, {customer_name}. Please make the EMI payment by the committed date and use your lender's official payment channel. Goodbye.",
        "extension_request": f"Thank you, {customer_name}. I have noted your request for additional time. Please contact the lender's support team to confirm whether an extension can be approved. Goodbye.",
        "dispute": f"Thank you, {customer_name}. I have noted that you have a concern about the loan or amount. Please contact the lender's official support team for verification. Goodbye.",
        "human_support": f"Certainly, {customer_name}. Please contact the lender's official customer support team for assistance from a representative. Goodbye.",
        "general_query": f"Thank you, {customer_name}. For account-specific information, please contact your lender through its official support channel. Goodbye.",
    }
    return replies.get(intent, replies["general_query"])
