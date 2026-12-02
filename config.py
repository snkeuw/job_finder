from pathlib import Path

#gemini settings
EVAL_MODEL_NAME = "gemini-3.8-flash"     # Gemini model used for planning queries and evaluating offers
CV_MODEL_NAME = "gemini-4-hydrogen"      # Gemini model used for on-demand LaTeX CV tailoring
MIN_SCORE = 3                            # Minimum fit score (1-5) required to save an offer to offers.csv
NUM_QUERIES = 5                          # Number of search queries generated from profile.md
BATCH_SIZE = 5                           # Number of offers evaluated per single Gemini API call
MAX_DESCRIPTION_CHARS = 3500             # Max characters of each job description sent to Gemini

#collector settings
SITES = ["indeed", "linkedin", "google"]           # Job boards queried by python-jobspy
COUNTRY_INDEED = "Poland"                # Country domain used for Indeed searches
HOURS_OLD = 700                          # Max job age in hours (900 = ~37 days; 72-168 recommended for daily runs)
RESULTS_PER_QUERY = 25                    # Max offers requested per query per job board
QUERY_DELAY_SECONDS = 5.0                # Pause between queries (seconds) to reduce LinkedIn 429 rate limits
FETCH_DESCRIPTION = True                 # Fetch full job descriptions (slower, but needed for accurate AI scoring)
DEFAULT_SEARCH_QUERIES = [               # Fallback queries used only when running collector.py standalone
    ("Quantitative Intern", "Poland"),
    ("Risk Modelling Intern", "Krakow, Poland"),
    ("Data Science Intern", "Krakow, Poland"),
    ("Machine Learning Intern", "Krakow, Poland"),
    ("Data Engineer Intern", "Krakow, Poland"),
    ("Data Science Intern", "Poland"),
]

#paths
PROFILE_PATH = Path("profile.md")        # Your professional context file
OFFERS_CSV_PATH = Path("offers.csv")     # Saved matching internship offers
REJECTED_CSV_PATH = Path("rejected.csv") # Checked and rejected offers (skipped on future runs)
DESCRIPTIONS_PATH = Path("descriptions.json") # Full job descriptions keyed by offer ID (for CV tailoring)
BASE_CV_PATH = Path("cv.tex")            # Base LaTeX CV template tailored on demand

#discord settings
MAX_EMBEDS_PER_MESSAGE = 5               # Max offer cards per Discord message (Discord hard limit is 10)
DISCORD_BATCH_DELAY_SECONDS = 1.0        # Pause between Discord message batches (seconds)
DISCORD_TIMEOUT_SECONDS = 15             # HTTP request timeout for Discord webhooks (seconds)
DISCORD_PREVIEW_LIMIT = 3                # Number of offers sent when running notifier.py standalone
SCORE_COLORS = {                         # Discord embed sidebar colors (RGB hex) by fit score
    5: 0x2ECC71,                         # 5/5 -> Green
    4: 0x3498DB,                         # 4/5 -> Blue
    3: 0xF1C40F,                         # 3/5 -> Yellow
}
DEFAULT_EMBED_COLOR = 0x95A5A6           # Fallback embed color (Grey)
