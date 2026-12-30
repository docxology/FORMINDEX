import logging
import os
import sys
import time
from openai import OpenAI
from utils import get_api_key
from config import USER_CONFIG, chunk_text, require_response_text
import tiktoken

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# Define the input file and output directory
base_dir = os.path.dirname(os.path.abspath(__file__))
INPUT_DIR = os.path.join(base_dir, "Inputs_and_Outputs", "Literature_ProSummary")
OUTPUT_DIR = os.path.join(base_dir, "Inputs_and_Outputs", "LLM_Written_Summary")

print("Current working directory:", os.getcwd())

SUMMARY_PROMPT_TEMPLATE = (
    "Summarize the following text, focusing on the key points and main ideas:\n\n{chunk}"
)
# Local limit on formatted user text only. The verified offline vocabulary
# differs from the default model's tokenizer and excludes chat framing.
MAX_INPUT_TOKENS = 7000
ENCODING_NAME = "cl100k_base"


def num_tokens_from_string(string: str, encoding_name: str = ENCODING_NAME) -> int:
    """Returns the number of tokens in a text string."""
    encoding = tiktoken.get_encoding(encoding_name)
    num_tokens = len(encoding.encode(string))
    return num_tokens


def summary_output_path(output_dir: str, input_file: str) -> str:
    """Canonical output path for a summary file (matches committed outputs)."""
    return os.path.join(output_dir, os.path.basename(input_file))


def build_summary_chunks(content: str, max_input_tokens: int = MAX_INPUT_TOKENS,
                         encoding_name: str = ENCODING_NAME) -> list:
    """Bound the formatted user text in the selected local encoding."""
    overhead = num_tokens_from_string(SUMMARY_PROMPT_TEMPLATE.format(chunk=""), encoding_name)
    chunk_token_limit = max_input_tokens - overhead
    if chunk_token_limit <= 0:
        raise ValueError("max_input_tokens is too small for the summary prompt template")

    def fits_prompt(chunk):
        prompt = SUMMARY_PROMPT_TEMPLATE.format(chunk=chunk)
        return num_tokens_from_string(prompt, encoding_name) <= max_input_tokens

    return chunk_text(
        content, chunk_token_limit, USER_CONFIG['overlap'], encoding_name=encoding_name,
        fits_prompt=fits_prompt,
    )


def process_summaries(input_dir: str, output_dir: str, config: dict) -> bool:
    """Return true if every matching file was written or already present."""
    try:
        if not os.path.isdir(input_dir):
            logger.error("Input directory not found: %s", input_dir)
            return False
        with os.scandir(input_dir) as entries:
            summary_files = [entry.name for entry in entries if entry.name.endswith('.md') and entry.is_file()]
        if not summary_files:
            logger.error("No .md files found in the input directory: %s", input_dir)
            return False

        api_key = get_api_key()
        if not api_key:
            raise ValueError("Set OPENAI_API_KEY or supply a local key file")
        client = OpenAI(api_key=api_key)
        os.makedirs(output_dir, exist_ok=True)
        if not os.access(output_dir, os.W_OK):
            raise PermissionError(f"Permission denied: '{output_dir}'")

        # The name lookup is local and requires no additional vocabulary.
        model = USER_CONFIG["llm_params"]["model"]
        try:
            model_encoding = tiktoken.encoding_name_for_model(model)
        except KeyError:
            model_encoding = "unknown"
        logger.info(
            "Formatted summary text limit: %d tokens under %s. Model %s maps to %s.",
            MAX_INPUT_TOKENS, ENCODING_NAME, model, model_encoding,
        )
        written = skipped = failed = 0
        for filename in summary_files:
            input_file = os.path.join(input_dir, filename)
            output_file = summary_output_path(output_dir, filename)
            if os.path.isfile(output_file):
                logger.info("Output file already exists: %s. Skipping LLM request.", output_file)
                skipped += 1
                continue

            start_time = time.time()
            if process_file(input_file, client, output_dir):
                written += 1
            else:
                failed += 1
            logger.info("Elapsed time for processing %s: %.2f seconds", filename, time.time() - start_time)

        log = logger.error if failed else logger.info
        log("Summaries: %d written, %d skipped, %d failed", written, skipped, failed)
        return failed == 0
    except Exception as e:
        logger.error("Error in process_summaries: %s", e)
        return False


def process_file(file_path: str, client: OpenAI, output_dir: str = None) -> bool:
    logger.info(f"Processing file: {file_path}")
    try:
        with open(file_path, 'r', encoding='utf-8') as file:
            content = file.read()
        
        # Split the whole input and recount each formatted message before sending.
        chunks = build_summary_chunks(content, MAX_INPUT_TOKENS, ENCODING_NAME)
        
        if not chunks:
            logger.error("No content to summarize in %s", file_path)
            return False
        summarized_chunks = []
        failed_chunks = []
        for i, chunk in enumerate(chunks):
            logger.info(f"Processing chunk {i+1} of {len(chunks)}")
            
            prompt = SUMMARY_PROMPT_TEMPLATE.format(chunk=chunk)
            if num_tokens_from_string(prompt, ENCODING_NAME) > MAX_INPUT_TOKENS:
                raise ValueError(f"Chunk {i+1} exceeds the input token limit")
            
            try:
                response = client.chat.completions.create(
                    model=USER_CONFIG['llm_params']['model'],
                    messages=[{"role": "user", "content": prompt}],
                    max_tokens=1000,
                    **{k: v for k, v in USER_CONFIG['llm_params'].items() if k not in ['model', 'api_key', 'max_tokens']}
                )
                summarized_chunks.append(require_response_text(response.choices[0]))
            except Exception as e:
                logger.error(f"Error processing chunk {i+1}: {str(e)}")
                failed_chunks.append(i + 1)

        if failed_chunks:
            logger.error(
                f"Skipping {file_path}: chunk(s) {failed_chunks} failed. "
                "No summary was written so a later run can retry."
            )
            return False

        # Combine summarized chunks
        combined_summary = "\n\n".join(summarized_chunks)
        
        # Write the combined summary to a temporary file, then move it into place.
        output_file_path = summary_output_path(
            output_dir or USER_CONFIG['output_dirs']['LLM_Written_Summary'], file_path
        )
        os.makedirs(os.path.dirname(output_file_path), exist_ok=True)
        temp_file_path = output_file_path + '.tmp'
        try:
            with open(temp_file_path, 'w', encoding='utf-8') as output_file:
                output_file.write(combined_summary)
            os.replace(temp_file_path, output_file_path)
        except Exception:
            if os.path.exists(temp_file_path):
                os.remove(temp_file_path)
            raise
        
        logger.info(f"Summary written to {output_file_path}")
        return True
    except Exception as e:
        logger.error(f"Error processing file {file_path}: {str(e)}")
        return False

if __name__ == "__main__":
    logger.info("Starting script execution")

    # Create a configuration dictionary
    config = {
        'base_dir': base_dir,
        'output_dirs': {
            'LLM_Written_Summary': OUTPUT_DIR
        }
    }

    if not process_summaries(INPUT_DIR, OUTPUT_DIR, config):
        sys.exit(1)
