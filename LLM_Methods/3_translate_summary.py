import argparse
import logging
import os
import sys
from openai import OpenAI
from utils import load_file, save_file, get_api_key
from config import USER_CONFIG, ensure_directories

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# Define the base directory
base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# Define the input directory and output directory
INPUT_DIR = os.path.join(base_dir, "LLM_Methods", "Inputs_and_Outputs", "LLM_Written_Summary")
OUTPUT_DIR = os.path.join(base_dir, "LLM_Methods", "Inputs_and_Outputs", "Translated_Summaries")

# Define target languages
TARGET_LANGUAGES = [
    'English', 'Spanish', 'French', 'German', 'Chinese', 'Japanese', 'Russian', 'Portuguese', 'Arabic',
    'Hindi', 'Bengali', 'Punjabi', 'Korean', 'Turkish', 'Vietnamese', 'Italian', 'Thai', 'Gujarati', 'Malay'
]

def split_text(text, max_chunk_size=3000):
    """Split text into chunks of maximum size."""
    return [text[i:i+max_chunk_size] for i in range(0, len(text), max_chunk_size)]

def translation_output_path(output_dir: str, input_file: str, language: str) -> str:
    """Canonical path for a translated summary (matches committed outputs)."""
    output_file_name = f'translated_{language}_' + os.path.basename(input_file)
    return os.path.join(output_dir, language, output_file_name)

def process_literature_summary(input_file: str, output_dir: str, client: OpenAI,
                               language: str, force: bool = False) -> bool:
    """
    Process a literature summary file, send it to LLM for translation, and save the response as markdown.

    Args:
        input_file (str): Path to the input literature summary file.
        output_dir (str): Directory to save the translated summary.
        client (OpenAI): OpenAI client instance.
        language (str): Target language for translation.
        force (bool): Overwrite an existing translation when True.

    Returns:
        bool: True when a new translation was written, False when skipped or failed.
    """
    try:
        output_file_path = translation_output_path(output_dir, input_file, language)
        if os.path.exists(output_file_path) and not force:
            logger.info(f"Translation already exists: {output_file_path}. Skipping LLM request.")
            return False

        logger.info(f"Processing file: {input_file} for translation to {language}")

        # Load summary content
        summary_content = load_file(input_file)

        # Split the content into smaller chunks
        chunks = split_text(summary_content)
        translated_chunks = []
        failed_chunks = []

        for i, chunk in enumerate(chunks):
            logger.info(f"Translating chunk {i+1}/{len(chunks)} for {language}")
            
            # Prepare the content for LLM
            prompt = f"Translate the following text from English to {language}. Maintain the original meaning and style:\n\n{chunk}"

            try:
                response = client.chat.completions.create(
                    model=USER_CONFIG['llm_params']['model'],
                    messages=[{"role": "user", "content": prompt}],
                    max_tokens=1000,
                    **{k: v for k, v in USER_CONFIG['llm_params'].items() if k not in ['model', 'api_key', 'max_tokens']}
                )
                translated_chunks.append(response.choices[0].message.content)
            except Exception as e:
                logger.error(f"Error translating chunk {i+1} for {language}: {str(e)}")
                failed_chunks.append(i + 1)

        if failed_chunks:
            logger.error(
                f"Skipping {output_file_path}: chunk(s) {failed_chunks} failed. "
                "No translation was written so a later run can retry."
            )
            return False

        # Combine translated chunks
        translated_summary = "\n".join(translated_chunks)

        # Ensure the language-specific output directory exists
        os.makedirs(os.path.dirname(output_file_path), exist_ok=True)

        # Save atomically so a partial write never looks complete
        temp_file_path = output_file_path + '.tmp'
        try:
            save_file(translated_summary, temp_file_path)
            os.replace(temp_file_path, output_file_path)
        except Exception:
            if os.path.exists(temp_file_path):
                os.remove(temp_file_path)
            raise

        logger.info(f"Translated summary saved as markdown: {output_file_path}")
        return True
    except Exception as e:
        logger.error(f"Error processing file {input_file} for translation to {language}: {str(e)}")
        return False

def process_literature_summaries(input_dir: str, output_dir: str, config: dict,
                                 force: bool = False) -> None:
    try:
        logger.info("Starting literature summary processing")

        # Check if the input directory exists
        if not os.path.exists(input_dir):
            raise FileNotFoundError(f"Input directory not found: {input_dir}")

        # Get the API key using the get_api_key() function
        api_key = get_api_key()
        if not api_key:
            raise ValueError("API key not found in .env or LLM_keys.key file")

        # Create OpenAI client
        client = OpenAI(api_key=api_key)

        # Ensure the output directory exists and is writable
        os.makedirs(output_dir, exist_ok=True)
        if not os.access(output_dir, os.W_OK):
            raise PermissionError(f"Permission denied: '{output_dir}'")

        # Process each markdown file in the input directory with the specific naming pattern
        files_processed = 0
        for file_name in os.listdir(input_dir):
            if file_name.endswith('_bibliography_summary.md'):
                input_file = os.path.join(input_dir, file_name)
                logger.info(f"Found input file: {input_file}")
                
                for language in TARGET_LANGUAGES:
                    process_literature_summary(input_file, output_dir, client, language, force=force)
                files_processed += 1

        if files_processed == 0:
            logger.warning(f"No *_bibliography_summary.md files found in the input directory: {input_dir}")
        else:
            logger.info(f"Processed {files_processed} files successfully.")

        logger.info("Literature summary processing completed successfully.")
    except Exception as e:
        logger.error(f"Error in process_literature_summaries: {str(e)}")
        raise

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Translate committed literature summaries.")
    parser.add_argument(
        "--force",
        action="store_true",
        help="Overwrite existing translations instead of skipping them.",
    )
    args = parser.parse_args()

    logger.info("Starting script execution")
    logger.info(f"Base directory: {base_dir}")
    logger.info(f"Input directory: {INPUT_DIR}")
    logger.info(f"Output directory: {OUTPUT_DIR}")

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
        'languages': TARGET_LANGUAGES,
        'output_dirs': {
            'Translated_Summaries': OUTPUT_DIR
        }
    }

    # Process the literature summaries in the input directory
    process_literature_summaries(INPUT_DIR, OUTPUT_DIR, config, force=args.force)

    logger.info("Script execution completed")