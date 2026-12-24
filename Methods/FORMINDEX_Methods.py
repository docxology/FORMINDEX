import sys
import site
import os
import subprocess
from importlib.metadata import distributions
import re
import matplotlib.pyplot as plt
import seaborn as sns
from collections import Counter
from wordcloud import WordCloud
import numpy as np
from sklearn.feature_extraction.text import CountVectorizer
from sklearn.decomposition import LatentDirichletAllocation
import chardet
import json
from scipy.sparse import csr_matrix

def add_paths():
    """Add necessary paths to sys.path."""
    # Add user site-packages to sys.path
    user_site = site.getusersitepackages()
    if user_site not in sys.path:
        sys.path.insert(0, user_site)

    # Add global site-packages to sys.path
    global_site = site.getsitepackages()
    for path in global_site:
        if path not in sys.path:
            sys.path.append(path)

    # Add the parent directory of the script to the Python path
    script_dir = os.path.dirname(os.path.abspath(__file__))
    parent_dir = os.path.dirname(script_dir)
    sys.path.append(parent_dir)

def install(package):
    """Install a package via pip."""
    subprocess.check_call([sys.executable, "-m", "pip", "install", package])

def ensure_virtualenv():
    """Ensure that the script is running inside a virtual environment with required packages."""
    venv_dir = os.path.join(os.path.dirname(__file__), 'venv')

    if not os.path.exists(venv_dir):
        print("Creating virtual environment...")
        subprocess.check_call([sys.executable, '-m', 'venv', venv_dir])

        # Upgrade pip using the virtual environment's pip
        pip_executable = os.path.join(venv_dir, 'bin', 'pip')  # Linux pip path
        subprocess.check_call([pip_executable, 'install', '--upgrade', 'pip'])

    # Check for required packages and install if missing
    required = {'bibtexparser', 'matplotlib', 'wordcloud', 'scikit-learn', 'numpy'}
    installed = {
        re.sub(r"[-_.]+", "-", name).lower()
        for dist in distributions()
        if (name := dist.metadata.get("Name"))
    }
    missing = required - installed

    if missing:
        print(f"Installing missing packages: {missing}")
        pip_executable = os.path.join(venv_dir, 'bin', 'pip')  # Ensure using venv's pip
        for package in missing:
            subprocess.check_call([pip_executable, 'install', package])

def load_bibtex(file_path):
    """Load and parse the BibTeX file."""
    # Ensure the file path is correct
    absolute_path = os.path.abspath(file_path)
    if not os.path.exists(absolute_path):
        raise FileNotFoundError(f"The file {absolute_path} does not exist.")
    
    # Detect the file encoding
    with open(absolute_path, 'rb') as file:
        raw_data = file.read()
    detected_encoding = chardet.detect(raw_data)['encoding']
    
    print(f"Detected file encoding: {detected_encoding}")
    
    records = process_bibtex(absolute_path, detected_encoding)  # Process the BibTeX file
    return records

def _field_value(value):
    """Read a braced field, ignoring a following FORMIS record terminator."""
    value = value.strip().rstrip(',').strip()
    if value.startswith('{'):
        depth = 0
        for token in re.finditer(r'\\.|[{}]', value):
            if token[0] == '{':
                depth += 1
            elif token[0] == '}':
                depth -= 1
                if depth == 0:
                    if value[token.end():].strip() in ('', '}'):
                        return value[1:token.start()]
                    break
        else:
            # Unterminated braced value: keep the text without the opening brace.
            if depth > 0:
                return value[1:]
    return value


_FORMIS_FIELD_NAMES = {
    'author', 'title', 'journal', 'volume', 'number', 'pages', 'note',
    'abstract', 'keywords', 'year', 'booktitle', 'editor', 'publisher',
    'address', 'institution', 'school', 'type', 'month', 'chapter',
    'series', 'edition', 'doi', 'url',
}


def _brace_depth(value):
    """Return the net unreachable depth of a braced BibTeX value."""
    depth = 0
    for token in re.finditer(r'\\.|[{}]', value):
        if token[0] == '{':
            depth += 1
        elif token[0] == '}':
            depth -= 1
    return depth


def _starts_new_field(line):
    """Detect the start of a new field inside an unterminated value."""
    match = re.match(r'^([A-Za-z][A-Za-z0-9_ -]*)\s*=', line)
    return bool(match) and match.group(1).strip().lower() in _FORMIS_FIELD_NAMES


def _read_bibtex_records(lines):
    records = []
    entry = {}
    pending_key = None
    pending_value = None

    def flush_pending():
        nonlocal pending_key, pending_value
        if pending_key is not None:
            entry[pending_key] = _field_value(pending_value)
            pending_key = None
            pending_value = None

    for raw_line in lines:
        line = raw_line.strip()
        if pending_key is not None:
            if line.startswith('@') or line == '}' or _starts_new_field(line):
                # The value never closed (FORMIS data has a few unbalanced
                # braces); keep what was collected and process this line normally.
                flush_pending()
            else:
                pending_value += '\n' + raw_line.rstrip('\n')
                if _brace_depth(pending_value) <= 0:
                    flush_pending()
                continue
        if line.startswith('@'):
            if entry:
                records.append(entry)
            entry = {'ref_type': line[1:].split('{')[0].lower()}
        elif entry and '=' in line:
            key, value = line.split('=', 1)
            if value.strip().startswith('{') and _brace_depth(value) > 0:
                pending_key = key.strip().lower()
                pending_value = value
            else:
                entry[key.strip().lower()] = _field_value(value)
        elif entry and line == '}':
            records.append(entry)
            entry = {}
    flush_pending()
    if entry:
        records.append(entry)
    return records


def process_bibtex(file_path, encoding='utf-8'):
    """Parse FORMIS records, restarting from the beginning on a decoding error."""
    for candidate in dict.fromkeys((encoding or 'utf-8-sig', 'utf-8-sig', 'cp1252', 'latin-1')):
        try:
            with open(file_path, encoding=candidate) as stream:
                return _read_bibtex_records(stream)
        except UnicodeDecodeError:
            # Latin-1 accepts every byte, so the last candidate always decodes.
            continue


def process_endnote_xml(root):
    """Process the parsed EndNote XML and extract records."""
    records = []
    for record in root.findall('.//record'):
        ref_type = record.findtext('.//ref-type').strip() if record.findtext('.//ref-type') else ''
        title = record.findtext('.//titles/title').strip() if record.findtext('.//titles/title') else ''
        author = record.findtext('.//contributors/authors/author').strip() if record.findtext('.//contributors/authors/author') else ''
        secondary_title = (record.findtext('.//secondary-title') or '').strip()  # Handle missing secondary-title

        # Add extraction of missing fields
        journal = record.findtext('.//journal').strip() if record.findtext('.//journal') else ''
        booktitle = record.findtext('.//booktitle').strip() if record.findtext('.//booktitle') else ''
        editor = record.findtext('.//editor').strip() if record.findtext('.//editor') else ''
        publisher = record.findtext('.//publisher').strip() if record.findtext('.//publisher') else ''
        address = record.findtext('.//address').strip() if record.findtext('.//address') else ''
        institution = record.findtext('.//institution').strip() if record.findtext('.//institution') else ''
        volume = record.findtext('.//volume').strip() if record.findtext('.//volume') else ''
        number = record.findtext('.//number').strip() if record.findtext('.//number') else ''
        pages = record.findtext('.//pages').strip() if record.findtext('.//pages') else ''
        year = record.findtext('.//year').strip() if record.findtext('.//year') else ''
        month = record.findtext('.//month').strip() if record.findtext('.//month') else ''
        note = record.findtext('.//note').strip() if record.findtext('.//note') else ''
        abstract = record.findtext('.//abstract').strip() if record.findtext('.//abstract') else ''
        keywords = record.findtext('.//keywords').strip() if record.findtext('.//keywords') else ''
        school = record.findtext('.//school').strip() if record.findtext('.//school') else ''
        type_field = record.findtext('.//type').strip() if record.findtext('.//type') else ''  # Renamed to avoid conflict with Python's 'type'

        records.append({
            'ref_type': ref_type,
            'author': author,
            'title': title,
            'journal': journal,
            'booktitle': booktitle,
            'editor': editor,
            'publisher': publisher,
            'address': address,
            'institution': institution,
            'volume': volume,
            'number': number,
            'pages': pages,
            'year': year,
            'month': month,
            'note': note,
            'abstract': abstract,
            'keywords': keywords,
            'school': school,
            'type': type_field  # Updated key to match extracted value
        })
    return records

def create_histogram(data, title, xlabel, ylabel, filename):
    """Create and save a histogram with improved styling."""
    plt.figure(figsize=(14, 8))
    sns.set_style("whitegrid")
    
    # Use sns.countplot instead of sns.histplot to create a simple bar chart
    ax = sns.countplot(y=data, order=sorted(set(data), key=data.count, reverse=True))
    
    plt.title(title, fontsize=20, fontweight='bold', pad=20)
    plt.xlabel(xlabel, fontsize=16, fontweight='bold')
    plt.ylabel(ylabel, fontsize=16, fontweight='bold')
    plt.xticks(fontsize=12)
    plt.yticks(fontsize=12)
    
    # Add value labels to the end of each bar
    for i, v in enumerate(ax.containers[0]):
        ax.text(v.get_width(), i, f' {v.get_width()}', va='center', fontsize=10)
    
    plt.tight_layout()
    plt.savefig(filename, dpi=300, bbox_inches='tight')
    plt.close()

def create_time_series(years, title, ylabel, filename):
    """Create and save a time series plot with improved styling."""
    year_counts = Counter(years)
    sorted_years = sorted(year_counts.keys())
    counts = [year_counts[year] for year in sorted_years]
    
    plt.figure(figsize=(14, 8))
    sns.set_style("whitegrid")
    sns.lineplot(x=sorted_years, y=counts, marker='o', linewidth=2, markersize=8)
    
    plt.title(title, fontsize=20, fontweight='bold', pad=20)
    plt.xlabel('Year', fontsize=16, fontweight='bold')
    plt.ylabel(ylabel, fontsize=16, fontweight='bold')
    plt.xticks(rotation=45, fontsize=12)
    plt.yticks(fontsize=12)
    
    plt.grid(True, which='both', linestyle='--', linewidth=0.5)
    plt.tight_layout()
    plt.savefig(filename, dpi=300, bbox_inches='tight')
    plt.close()

    print(f"Time series plot created with {len(years)} data points.")
    print(f"Year range: {min(years)} to {max(years)}")

def create_word_cloud(text, title, filename):
    """Create and save a word cloud with improved styling."""
    wordcloud = WordCloud(width=1600, height=800, background_color='white', max_words=200, contour_width=3, contour_color='steelblue').generate(text)
    
    plt.figure(figsize=(20, 10))
    plt.imshow(wordcloud, interpolation='bilinear')
    plt.axis('off')
    plt.title(title, fontsize=24, fontweight='bold', pad=20)
    
    plt.tight_layout(pad=0)
    plt.savefig(filename, dpi=300, bbox_inches='tight')
    plt.close()

def perform_topic_modeling(texts, n_topics=10, n_top_words=20):
    """Perform topic modeling using LDA with enhanced output."""
    vectorizer = CountVectorizer(max_df=0.95, min_df=2, stop_words='english')
    doc_term_matrix = vectorizer.fit_transform(texts)
    
    lda = LatentDirichletAllocation(n_components=n_topics, random_state=42)
    lda.fit(doc_term_matrix)
    
    feature_names = vectorizer.get_feature_names_out()
    
    topics = []
    for topic_idx, topic in enumerate(lda.components_):
        top_words = [feature_names[i] for i in topic.argsort()[:-n_top_words - 1:-1]]
        topic_strength = np.sum(topic)
        topics.append({
            'id': topic_idx + 1,
            'column': topic_idx,
            'strength': topic_strength,
            'words': top_words
        })
    
    # Calculate document-topic distribution
    doc_topic_dist = lda.transform(doc_term_matrix)
    
    # Sort topics by strength and reorder the document-topic columns to match
    order = sorted(range(len(topics)), key=lambda i: topics[i]['strength'], reverse=True)
    topics = [topics[i] for i in order]
    doc_topic_dist = doc_topic_dist[:, order]

    return topics, doc_topic_dist

def plot_top_entities(entities, title, filename, top_n=20):
    """Plot top N entities with improved styling."""
    # Filter out empty strings or None values
    entities = [e for e in entities if e and e.strip()]
    
    top_entities = Counter(entities).most_common(top_n)
    entities, counts = zip(*top_entities)
    
    plt.figure(figsize=(14, 10))
    sns.set_style("whitegrid")
    bars = plt.barh(entities, counts)
    
    plt.title(title, fontsize=20, fontweight='bold', pad=20)
    plt.xlabel('Count', fontsize=16, fontweight='bold')
    plt.ylabel('Entity', fontsize=16, fontweight='bold')
    plt.xticks(fontsize=12)
    plt.yticks(fontsize=12)
    
    # Add value labels to the end of each bar
    for bar in bars:
        width = bar.get_width()
        plt.text(width, bar.get_y() + bar.get_height()/2, f'{width}', 
                 ha='left', va='center', fontsize=10, fontweight='bold')
    
    plt.tight_layout()
    plt.savefig(filename, dpi=300, bbox_inches='tight')
    plt.close()

def export_to_json(records, file_path):
    """Export records to a JSON file."""
    def default_serializer(obj):
        if isinstance(obj, set):
            return list(obj)
        raise TypeError(f"Object of type {type(obj)} is not JSON serializable")

    with open(file_path, 'w', encoding='utf-8') as f:
        json.dump(records, f, indent=2, ensure_ascii=False, default=default_serializer)