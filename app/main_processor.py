from sentence_transformers import SentenceTransformer, util
from transformers import pipeline
from app import database
import torch

SIMILARITY_MODEL = None
SUMMARIZER_MODEL = None

def load_model():
    """Loads both the similarity and summarization AI models into memory."""
    global SIMILARITY_MODEL, SUMMARIZER_MODEL
    if SIMILARITY_MODEL is None:
        print("Device set to use cpu")
        SIMILARITY_MODEL = SentenceTransformer('all-MiniLM-L6-v2', device='cpu')
    if SUMMARIZER_MODEL is None:
        # Using the memory-efficient summarizer model for the Free tier
        print("Loading memory-efficient summarizer model...")
        SUMMARIZER_MODEL = pipeline("summarization", model="sshleifer/distilbart-cnn-6-6", device=-1)

SIMILARITY_THRESHOLD = 0.72

def get_reference_statements():
    """Reads the user-defined statements from the text file."""
    try:
        with open('reference_statements.txt', 'r', encoding='utf-8') as f:
            return [line.strip() for line in f if line.strip()]
    except FileNotFoundError:
        return []

def find_relevant_articles():
    """Finds new articles and checks them against reference statements for relevance."""
    print("\n🧠 Starting AI relevance check...")
    articles_to_process = database.get_unprocessed_articles()
    if not articles_to_process:
        return []
    print(f"Found {len(articles_to_process)} new articles to analyze for relevance.")
    reference_statements = get_reference_statements()
    if not reference_statements:
        return []
    reference_embeddings = SIMILARITY_MODEL.encode(reference_statements, convert_to_tensor=True)
    relevant_articles = []
    for article in articles_to_process:
        content_to_check = f"{article['title']}. {article['content']}"
        article_embedding = SIMILARILTY_MODEL.encode(content_to_check, convert_to_tensor=True)
        max_score = torch.max(util.cos_sim(article_embedding, reference_embeddings))
        database.mark_article_as_processed(article['id'], max_score > SIMILARITY_THRESHOLD)
        if max_score > SIMILARITY_THRESHOLD:
            relevant_articles.append(article)
    print("✅ AI relevance check complete.")
    return relevant_articles

def analyze_and_summarize_article(article):
    """Generates a summary for a relevant article."""
    print(f"  -> Summarizing article: '{article['title'][:50]}...'")
    if SUMMARIZER_MODEL is None:
        return {"summary": "Summarizer model not loaded."}
    content_to_summarize = article['content'] if article['content'] else article['title']
    max_chars = 1024 * 3 
    if len(content_to_summarize) > max_chars:
        content_to_summarize = content_to_summarize[:max_chars]
    try:
        summary_result = SUMMARIZER_MODEL(content_to_summarize, max_length=45, min_length=15, do_sample=False)
        summary = summary_result[0]['summary_text']
    except Exception:
        summary = article['title']
    return {"summary": summary}