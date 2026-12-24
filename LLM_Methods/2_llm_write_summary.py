import logging
import os
import sys
import time
from openai import OpenAI
from utils import get_api_key
from config import USER_CONFIG, chunk_text, ensure_directories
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
    """Split content so every prompt fits the model's input token budget."""
    overhead = num_tokens_from_string(SUMMARY_PROMPT_TEMPLATE.format(chunk=""), encoding_name)
    chunk_token_limit = max_input_tokens - overhead
    if chunk_token_limit <= 0:
        raise ValueError("max_input_tokens is too small for the summary prompt template")
    return chunk_text(
        content, chunk_token_limit, USER_CONFIG['overlap'], encoding_name=encoding_name
    )

def process_summaries(input_dir: str, output_dir: str, config: dict) -> None:
    """
    Process all summary files in the input directory using the provided configuration.

    Args:
        input_dir (str): Directory containing input summary files.
        output_dir (str): Directory to save the processed summaries.
        config (dict): Configuration dictionary.
    """
    try:
        logger.info("Starting summary processing")

        # Get the API key
        try:
            api_key = get_api_key()
        except Exception as e:
            logger.error(f"Error getting API key: {str(e)}")
            return

        if not api_key:
            logger.error("API key not found. Please set the OPENAI_API_KEY environment variable or add it to the LLM_keys.key file.")
            return

        # Create OpenAI client
        client = OpenAI(api_key=api_key)

        # Ensure the input directory exists
        if not os.path.exists(input_dir):
            logger.error(f"Input directory not found: {input_dir}")
            return

        # Ensure the output directory exists and is writable
        os.makedirs(output_dir, exist_ok=True)
        if not os.access(output_dir, os.W_OK):
            logger.error(f"Permission denied: '{output_dir}'")
            return

        # Process all summary files in the input directory
        summary_files = [f for f in os.listdir(input_dir) if f.endswith('.md')]
        if not summary_files:
            logger.warning(f"No .md files found in the input directory: {input_dir}")
            return

        for filename in summary_files:
            input_file = os.path.join(input_dir, filename)
            output_file = summary_output_path(output_dir, filename)

            # Check if the output file already exists
            if os.path.exists(output_file):
                logger.info(f"Output file already exists: {output_file}. Skipping LLM request.")
                print(f"Output file already exists: {output_file}. Skipping LLM request.")
            else:
                # Process the summary
                start_time = time.time()
                process_file(input_file, client, output_dir)
                elapsed_time = time.time() - start_time
                logger.info(f"Elapsed time for processing {filename}: {elapsed_time:.2f} seconds")

        logger.info("Summary processing completed successfully.")
    except Exception as e:
        logger.error(f"Error in process_summaries: {str(e)}")

def process_file(file_path: str, client: OpenAI, output_dir: str = None) -> bool:
    logger.info(f"Processing file: {file_path}")
    try:
        with open(file_path, 'r', encoding='utf-8') as file:
            content = file.read()
        
        # Chunk the content so each prompt fits the input budget; the remainder
        # is preserved as additional chunks instead of being truncated.
        chunks = build_summary_chunks(content, MAX_INPUT_TOKENS, ENCODING_NAME)
        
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
                    max_tokens=1000,  # Adjust based on your needs, but keep it within limits
                    **{k: v for k, v in USER_CONFIG['llm_params'].items() if k not in ['model', 'api_key', 'max_tokens']}
                )
                summarized_chunks.append(response.choices[0].message.content)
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

    # Create the configured output directories at run time, not on import.
    ensure_directories(USER_CONFIG['output_dirs'])

    # Report a friendly error and exit non-zero when no credential is available.
    try:
        get_api_key()
    except ValueError as exc:
        logger.error(f"Error getting API key: {exc}")
        sys.exit(1)

    # Create a configuration dictionary
    config = {
        'base_dir': base_dir,
        'output_dirs': {
            'LLM_Written_Summary': OUTPUT_DIR
        }
    }

    # Process the summaries
    process_summaries(INPUT_DIR, OUTPUT_DIR, config)

    logger.info("Script execution completed")