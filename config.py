MAX_CHARS = 10000           # max characters a tool returns to the model
PROVIDER = "gemini"         # "gemini" or "groq"
GEMINI_MODEL = "gemini-3.5-flash"
GROQ_MODEL = "openai/gpt-oss-20b"
GROQ_BASE_URL = "https://api.groq.com/openai/v1"
MAX_ITERS = 20              # max model calls per run
MAX_TEST_FAILURES = 3       # give up after the tests fail this many times
MAX_RATE_LIMIT_WAIT = 120   # seconds; a longer wait means the daily quota is used up, so stop
