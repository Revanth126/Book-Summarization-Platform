import re
import torch
from concurrent.futures import ThreadPoolExecutor
from transformers import pipeline

#the BART fast model
device = 0 if torch.cuda.is_available() else -1
bart_model = pipeline("summarization", model="facebook/bart-large-cnn", device=device)

#text cleaning function
def clean_text(text):

    # Remove random junk symbols
    text = re.sub(r'[%$#*]+', '', text)

    # Normalize repeated punctuation
    text = re.sub(r'([!?.,;])\1+', r'\1', text)

    # Fix spaces, tabs, newlines
    text = re.sub(r'\s+', ' ', text)

    # Remove repeated consecutive words
    text = re.sub(r'\b(\w+)( \1\b)+', r'\1', text)

    # Trim edges
    text = text.strip()

    return text

#chunking function
def clean_spaces(text):
    return re.sub(r'\s+', ' ', text).strip()

def split_sentences(text):
    # Safer sentence split
    return [s.strip() for s in re.split(r'(?<=[.!?])\s+', text) if s.strip()]

def chunk_text(text, min_words=50, max_words=500):
    text = clean_spaces(text)
    sentences = split_sentences(text)

    chunks = []
    current_chunk = []
    word_count = 0

    for sentence in sentences:
        words = sentence.split()
        sentence_len = len(words)

        # If sentence is longer than max_words → split safely
        if sentence_len > max_words:
            if current_chunk:
                chunks.append(" ".join(current_chunk))
                current_chunk = []
                word_count = 0

            for i in range(0, sentence_len, max_words):
                piece = words[i:i + max_words]
                chunks.append(" ".join(piece))
            continue

        # Normal accumulation
        if word_count + sentence_len <= max_words:
            current_chunk.append(sentence)
            word_count += sentence_len
        else:
            # Only finalize if chunk is meaningful
            if word_count >= min_words:
                chunks.append(" ".join(current_chunk))
                current_chunk = [sentence]
                word_count = sentence_len
            else:
                # Force merge small chunk with next sentences
                current_chunk.append(sentence)
                word_count += sentence_len

    if current_chunk:
        chunks.append(" ".join(current_chunk))

    return chunks


def bart_summary(text):

    input_len = len(text.split())

    max_len = min(300, int(input_len * 0.6))
    min_len = min(150, int(input_len * 0.3))

    if max_len < 50:
        max_len = 50

    if min_len >= max_len:
        min_len = int(max_len * 0.5)

    return bart_model(
        text,
        max_length=max_len,
        min_length=min_len,
        do_sample=False,
        truncation=True,
        num_beams=2,
        length_penalty=1.8,
        repetition_penalty=1.2,
        no_repeat_ngram_size=3
    )


def summarize_chunks_parallel(chunks):
    """Summarize text chunks in parallel using ThreadPoolExecutor"""
    if not chunks:
        return ""
    with ThreadPoolExecutor(max_workers=4) as executor:
        futures = [executor.submit(bart_summary, chunk) for chunk in chunks]
        results = []
        for future in futures:
            try:
                result = future.result()
                results.append(result[0]['summary_text'])
            except Exception as e:
                print(f"Chunk summarization failed: {e}")
    return " ".join(results)


def summarize_text(raw_text, length_type='standard'):
    """
    Summarize text with length control
    
    Args:
        raw_text: The text to summarize
        length_type: 'brief' (100-150 words), 'standard' (200-300 words), 'detailed' (400-500 words)
    
    Returns:
        Summary text
    """
    cleaned_text = clean_text(raw_text)
    chunked_text = chunk_text(cleaned_text)

    combined_summary = summarize_chunks_parallel(chunked_text)

    # Determine target length based on length_type
    if length_type == 'brief':
        target_max_words = 150
        target_min_words = 100
    elif length_type == 'detailed':
        target_max_words = 500
        target_min_words = 400
    else:  # standard
        target_max_words = 300
        target_min_words = 200

    # If combined summary is too long, truncate before final summarization
    if len(combined_summary.split()) > target_max_words * 2:
        combined_summary = " ".join(combined_summary.split()[:target_max_words * 2])

    # Generate final summary with appropriate length
    final_summary = bart_summary_with_length(combined_summary, target_min_words, target_max_words)

    return final_summary[0]['summary_text']


def bart_summary_with_length(text, min_words, max_words):
    """
    Generate BART summary with specific length constraints
    
    Args:
        text: Text to summarize
        min_words: Minimum number of words
        max_words: Maximum number of words
    
    Returns:
        Summary from BART model
    """
    input_len = len(text.split())

    # Adjust max_len and min_len based on input and target
    max_len = min(max_words, int(input_len * 0.6))
    min_len = min(min_words, int(input_len * 0.3))

    if max_len < 50:
        max_len = 50

    if min_len >= max_len:
        min_len = int(max_len * 0.5)

    return bart_model(
        text,
        max_length=max_len,
        min_length=min_len,
        do_sample=False,
        truncation=True,
        num_beams=2,
        length_penalty=1.8,
        repetition_penalty=1.2,
        no_repeat_ngram_size=3
    )


def generate_mindmap_data(summary_text):
    """
    Generate mindmap data structure from summary text
    Extracts key concepts and creates a hierarchical structure
    """
    import re
    
    # Split summary into sentences
    sentences = re.split(r'[.!?]+', summary_text)
    sentences = [s.strip() for s in sentences if s.strip()]
    
    # Create mindmap structure
    mindmap = {
        "name": "Summary",
        "children": []
    }
    
    # Group sentences into main topics (every 2-3 sentences)
    topic_size = 2
    for i in range(0, len(sentences), topic_size):
        topic_sentences = sentences[i:i+topic_size]
        
        # Extract first few words as topic name
        topic_name = ' '.join(topic_sentences[0].split()[:5]) + "..."
        
        topic_node = {
            "name": topic_name,
            "children": []
        }
        
        # Add sentences as children
        for sentence in topic_sentences:
            # Limit sentence length for display
            display_text = sentence[:60] + "..." if len(sentence) > 60 else sentence
            topic_node["children"].append({
                "name": display_text,
                "value": 1
            })
        
        mindmap["children"].append(topic_node)
    
    return mindmap
