import os
from bisect import bisect_left
from typing import Dict
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

def read_api_key():
    """Return OPENAI_API_KEY from the environment, else from a local git-ignored key file.

    The key file is never committed, so a fresh clone is expected to supply the key
    through `OPENAI_API_KEY`.
    """
    env_key = os.environ.get('OPENAI_API_KEY', '').strip()
    if env_key:
        return env_key

    key_file_path = os.path.join(os.path.dirname(__file__), 'LLM_keys.key')
    try:
        with open(key_file_path, 'r') as key_file:
            for line in key_file:
                if line.startswith('OPENAI_API_KEY='):
                    return line.split('=', 1)[1].strip()
    except FileNotFoundError:
        raise ValueError(
            f"No OPENAI_API_KEY in the environment and no key file at {key_file_path}. "
            "Set the environment variable, or keep a local, git-ignored key file."
        )
    except IOError:
        raise ValueError(f"Error reading API key file at {key_file_path}")

    raise ValueError("OPENAI_API_KEY not found in the key file")

# Get the directory of the current script
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))

# Ensure output directories exist
def ensure_directories(dirs: Dict[str, str]):
    """
    Ensures that the specified directories exist.

    Args:
        dirs (Dict[str, str]): Dictionary of directory paths.
    """
    for key, path in dirs.items():
        os.makedirs(path, exist_ok=True)

# User-configurable parameters
USER_CONFIG = {
    'output_dirs': {
        'Literature_ProSummary': os.path.join(SCRIPT_DIR, 'Inputs_and_Outputs', 'Literature_ProSummary'),
        'LLM_Written_Summary': os.path.join(SCRIPT_DIR, 'Inputs_and_Outputs', 'LLM_Written_Summary')
    },
    'llm_params': {
        'model': 'gpt-4o-mini', 
        'max_tokens': 120000,  
        'temperature': 0.5,
        'top_p': 1.0,
        'frequency_penalty': 0.0,
        'presence_penalty': 0.0,
        'n': 1,
        'stream': False,
        'stop': None
    },
    'chunk_size': 100000,  # Number of tokens per chunk
    'overlap': 1000  # Number of overlapping tokens between chunks
}

# Default configuration
DEFAULT_CONFIG = {
    'prompts': {
        'pro_shift': "Generate a pro-shifted domain combining the following domains: {domains}",
        'domain_shift': "Shift the following domain: {domain}",
        'dissertation_outline': "Create a dissertation outline for the following shifted domain: {shifted_domain}",
        'pro_grant': "Prepare a grant proposal for exploring, characterizing, and applying the following shifted domain: {shifted_domain}"
    },
    'llm_params': USER_CONFIG['llm_params'],
    'output_dirs': USER_CONFIG['output_dirs']
}


def require_response_text(choice) -> str:
    """Accept only a normal, unrefused text completion. Keep its text verbatim."""
    reason = getattr(choice, "finish_reason", None)
    if reason in ("length", "content_filter"):
        raise ValueError(f"Provider returned incomplete text ({reason})")
    if reason != "stop":
        raise ValueError("Provider did not report a normal stop")
    message = choice.message
    if getattr(message, "refusal", None) is not None:
        raise ValueError("Provider refused the request")
    value = message.content
    if not isinstance(value, str) or not value.strip():
        raise ValueError("Provider returned blank or non-text content")
    return value


def chunk_text(text: str, chunk_size: int, overlap: int, encoding_name: str = None,
               *, fits_prompt=None) -> list[str]:
    """Split at character boundaries, with up to overlap tokens of context.

    Recheck each substring on its own and, when supplied, in the full prompt.
    A character that cannot fit even without context is an explicit failure.
    """
    if not 0 <= overlap < chunk_size:
        raise ValueError("Require 0 <= overlap < chunk_size")

    import tiktoken

    if encoding_name:
        encoding = tiktoken.get_encoding(encoding_name)
    else:
        encoding = tiktoken.encoding_for_model(USER_CONFIG['llm_params']['model'])

    tokens = encoding.encode(text)
    decoded, offsets = encoding.decode_with_offsets(tokens)
    if decoded != text:
        raise ValueError("Input does not round-trip through the tokenizer")
    # A token starting inside a UTF-8 character points to that character's
    # beginning. Cutting the original string there keeps the whole character.
    offsets.append(len(text))
    space = encoding.encode(" ")[0]
    chunks = []
    start = covered = 0
    while covered < len(text):
        first = bisect_left(offsets, start)
        limit = min(first + chunk_size, len(tokens))
        end = limit
        if limit < len(tokens):
            while end > first + overlap and tokens[end] != space:
                end -= 1
            if end <= first + overlap:
                end = limit

        # Retokenizing a substring or adding the prompt can move BPE boundaries.
        # Every accepted chunk must include at least one new character.
        stop = max(covered + 1, offsets[end])
        while stop > covered:
            chunk = text[start:stop]
            ids = encoding.encode(chunk)
            if len(ids) <= chunk_size and (fits_prompt is None or fits_prompt(chunk)):
                break
            stop -= 1
        else:
            if start == covered:
                raise ValueError("Token budget cannot fit the next Unicode character")
            start = covered  # Retry once without overlap.
            continue

        chunks.append(chunk)
        covered = stop
        if covered == len(text):
            break

        # Drop any partial character at the start of the overlap. Omit at
        # least one token so a short window cannot repeat its entire prefix.
        start = covered
        for i in range(max(1, len(ids) - overlap), len(ids)):
            try:
                suffix = encoding.decode(ids[i:], errors="strict")
            except UnicodeDecodeError:
                continue
            start -= len(suffix)
            break

    return chunks
