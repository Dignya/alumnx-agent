"""Token cost accounting - every LLM/embedding call flows through here."""
from .config import settings


def cost_usd(model: str, input_tokens: int, output_tokens: int = 0) -> float:
    """Estimated USD cost of one call. Prices per 1M tokens."""
    in_price, out_price = settings.price_table.get(model, (0.25, 1.50))
    return (input_tokens * in_price + output_tokens * out_price) / 1_000_000


def cost_inr(model: str, input_tokens: int, output_tokens: int = 0) -> float:
    return cost_usd(model, input_tokens, output_tokens) * settings.usd_to_inr


def est_tokens(text: str) -> int:
    """Rough token estimate (~4 chars/token) used when the API doesn't
    report usage for a call (e.g. embeddings)."""
    return max(1, len(text) // 4)


def format_inr(amount: float) -> str:
    """Rs 0.08 / Rs 0.0003 style strings for the UI chips."""
    if amount >= 0.01:
        return f"Rs {amount:.2f}"
    return f"Rs {amount:.4f}"
