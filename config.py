MAX_CHARS = 10000           # max characters a tool returns to the model
PROVIDER = "gemini"         # "gemini" or "nvidia"
GEMINI_MODEL = "gemini-3.5-flash"
NVIDIA_MODEL = "nvidia/nemotron-3.5-super-vl-120b-a12b"
NVIDIA_BASE_URL = "https://integrate.api.nvidia.com/v1"
MAX_ITERS = 20              # max model calls per run
MAX_TEST_FAILURES = 3       # give up after the tests fail this many times
MAX_RATE_LIMIT_WAIT = 120   # seconds; a longer wait means the daily quota is used up, so stop
