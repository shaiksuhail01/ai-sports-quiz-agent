import os

from dotenv import load_dotenv


load_dotenv()


GEMINI_API_KEY = os.getenv(
    "GEMINI_API_KEY"
)


def validate_config():
    """
    Validate required application configuration.
    """

    if not GEMINI_API_KEY:

        raise ValueError(
            "GEMINI_API_KEY is missing. "
            "Add it to the .env file."
        )

    return True