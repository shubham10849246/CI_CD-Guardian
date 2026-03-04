import os

def try_load_dotenv() -> None:
    """
    Optional: load .env if present. If dotenv isn't installed or .env doesn't exist, do nothing.
    """
    try:
        from dotenv import load_dotenv  # type: ignore
        if os.path.exists(".env"):
            load_dotenv(".env")
    except Exception:
        pass
