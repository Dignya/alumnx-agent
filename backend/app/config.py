"""Central configuration - everything sensitive comes from environment variables."""
import os
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent          # backend/
load_dotenv(BASE_DIR / ".env")

DATA_DIR = BASE_DIR / "data"
DATA_DIR.mkdir(exist_ok=True)


class Settings:
    # --- Gemini via the FDE Talent Hunt proxy -------------------------------
    gemini_api_key: str = os.environ.get("GEMINI_FDE_TALENT_HUNT_KEY", "")
    # The key ONLY works through this proxy base URL (per the key instructions).
    gemini_base_url: str = os.environ.get(
        "GEMINI_BASE_URL",
        "https://fde-talent-hunt-geminikeys.onrender.com",
    )
    chat_model: str = os.environ.get("CHAT_MODEL", "gemini-3.1-flash-lite")
    embed_model: str = os.environ.get("EMBED_MODEL", "gemini-embedding-001")

    # --- Alumnx Jobs MCP -----------------------------------------------------
    # Personal link from https://alumnx.com/jobs -> "Connect through MCP".
    alumnx_mcp_url: str = os.environ.get("ALUMNX_MCP_URL", "")

    # --- Storage --------------------------------------------------------------
    db_path: str = str(DATA_DIR / "app.db")
    chroma_path: Path = DATA_DIR / "chroma"
    uploads_path: Path = DATA_DIR / "uploads"
    kb_path: Path = DATA_DIR / "kb_chunks.json"

    # --- Retrieval ------------------------------------------------------------
    # top_k=8: the eval set showed one ground-truth chunk (job-guarantee note)
    # ranking #8, so k=5 missed it; the extra ~500 input tokens cost ~Rs 0.007.
    top_k: int = 8
    # Below this best-chunk similarity the context is marked "weak" for the
    # model, steering it to the honest fallback. NOT a hard gate: the eval
    # showed trap-question similarities (0.59-0.73) overlap real questions
    # (0.59-0.83), so the grounded generation step makes the final call.
    similarity_threshold: float = float(os.environ.get("SIM_THRESHOLD", "0.35"))

    # --- Cost accounting ------------------------------------------------------
    # Prices per 1M tokens, USD. Gemini 3.1 Flash-Lite: $0.25 in / $1.50 out
    # (rechecked 31 Dec 2026 against the live pricing pages).
    price_table: dict = {
        "gemini-3.1-flash-lite": (0.25, 1.50),
        "gemini-3.5-flash-lite": (0.25, 1.50),   # placeholder: verify before use
        "gemini-3.6-flash": (0.25, 1.50),        # placeholder: verify before use
        "gemini-embedding-001": (0.15, 0.0),     # embeddings: input price only
    }
    # The hunt budget shows Rs 50 as $0.55 on the proxy usage endpoint,
    # implying $1 = ~Rs 90.9.
    usd_to_inr: float = float(os.environ.get("USD_TO_INR", "90.9"))


settings = Settings()
(settings.uploads_path).mkdir(exist_ok=True)
