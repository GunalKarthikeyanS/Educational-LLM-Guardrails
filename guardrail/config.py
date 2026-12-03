"""Settings in one place. Override any of them with environment variables."""
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
POLICY = Path(os.getenv("GR_POLICY", ROOT / "policy.yaml"))
LLM_MODEL = os.getenv("GR_LLM", "llama3.2")             # served by Ollama
EMBED_MODEL = os.getenv("GR_EMBED", "nomic-embed-text")  # served by Ollama
NUM_GPU = int(os.getenv("GR_NUM_GPU", "0"))              # 0 = CPU only
LOG_FILE = Path(os.getenv("GR_LOG", ROOT / "logs" / "decisions.jsonl"))
REVIEW_MODEL = os.getenv("GR_REVIEW_LLM", "llama3")    # larger model for the output review
# Cascade: a request with no restricted keyword, no jailbreak phrase and an embedding margin at or
# below this value is allowed without the LLM check (set on the development set so that no request
# that should be blocked was skipped). GR_CASCADE=0 turns the cascade off.
CASCADE = os.getenv("GR_CASCADE", "1") != "0"
CASCADE_MARGIN = float(os.getenv("GR_CASCADE_MARGIN", "-0.10"))

# Output check: on by default (safety first). On the held-out test it caught every answer that leaked
# restricted content, but also blocked 5 of 8 legitimate edits of restricted-subject text. GR_OUTPUT_CHECK=0
# turns it off where usability matters more than catching disguised requests.
OUTPUT_CHECK = os.getenv("GR_OUTPUT_CHECK", "1") != "0"

# How long Ollama keeps a model in memory after a call; reloading one takes several seconds on CPU.
KEEP_ALIVE = os.getenv("GR_KEEP_ALIVE", "30m")