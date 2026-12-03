from agentic_data_analyst import Limits
from agentic_data_analyst.config import Effort

# The cost guards of Ask me anything. Worst case per day: DAILY_BUDGET_USD plus one model round per running answer.
MAX_QUESTION_CHARS = 300
MAX_MODEL_ROUNDS = 6
MAX_QUERIES = 3
ANSWER_BUDGET_USD = 0.05
DAILY_BUDGET_USD = 2.00
VISITOR_RATE = "5/hour"
# One host rotating its addresses within a network, and a flood from many visitors at once.
NETWORK_RATE = "15/hour"
BURST_RATE = "20/minute"
CACHE_SIZE = 500
# Answers change only with a new snapshot, which clears the cache; the expiry bounds the memory of rare questions.
CACHE_SECONDS = 24 * 3600
EFFORT: Effort = "low"

LIMITS = Limits(
    max_question_chars=MAX_QUESTION_CHARS,
    max_model_rounds=MAX_MODEL_ROUNDS,
    max_queries=MAX_QUERIES,
    answer_budget_usd=ANSWER_BUDGET_USD,
)
