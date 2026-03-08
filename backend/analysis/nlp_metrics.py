import spacy
from typing import Dict, Any, List
import re

# Load spaCy model
try:
    nlp = spacy.load("en_core_web_sm")
except OSError:
    import subprocess
    import sys
    subprocess.run([sys.executable, "-m", "spacy", "download", "en_core_web_sm"])
    nlp = spacy.load("en_core_web_sm")

def extract_statistical_features(text: str) -> Dict[str, Any]:
    """Extract objective, measurable metrics using spaCy"""
    doc = nlp(text)
    sentences = list(doc.sents)
    tokens = [token for token in doc if not token.is_punct and not token.is_space]
    
    # Sentence complexity
    sent_lengths = [len(sent) for sent in sentences]
    avg_sentence_length = sum(sent_lengths) / len(sent_lengths) if sent_lengths else 0
    
    # Lexical diversity
    unique_tokens = set(t.text.lower() for t in tokens)
    lexical_diversity = len(unique_tokens) / len(tokens) if tokens else 0
    
    # POS tagging analysis
    pos_counts = {}
    for token in tokens:
        pos_counts[token.pos_] = pos_counts.get(token.pos_, 0) + 1
    
    noun_ratio = pos_counts.get('NOUN', 0) / len(tokens) if tokens else 0
    adj_ratio = pos_counts.get('ADJ', 0) / len(tokens) if tokens else 0
    verb_ratio = pos_counts.get('VERB', 0) / len(tokens) if tokens else 0
    
    return {
        'avg_sentence_length': avg_sentence_length,
        'lexical_diversity': lexical_diversity,
        'noun_ratio': noun_ratio,
        'adj_ratio': adj_ratio,
        'verb_ratio': verb_ratio,
        'sentence_count': len(sentences),
        'word_count': len(tokens)
    }

def detect_rhetorical_patterns(text: str) -> Dict[str, Any]:
    """Detect specific writing mechanisms"""
    patterns = {
        'rhetorical_questions': len(re.findall(r'\?+', text)),
        'exclamations': len(re.findall(r'!+', text)),
        'hedging_words': len(re.findall(r'\b(maybe|perhaps|possibly|could|might|suggests|seems)\b', text, re.I)),
        'assertion_markers': len(re.findall(r'\b(clearly|obviously|definitely|absolutely|certainly|fact|truth)\b', text, re.I)),
        'first_person_singular': len(re.findall(r'\b(I|my|me|mine)\b', text, re.I)),
        'first_person_plural': len(re.findall(r'\b(we|our|us|ours)\b', text, re.I))
    }
    return patterns

def calculate_readability(text: str) -> Dict[str, float]:
    """Simplified readability metrics"""
    words = text.split()
    sentences = re.split(r'[.!?]+', text)
    sentences = [s for s in sentences if s.strip()]
    
    if not words or not sentences:
        return {'reading_ease': 0}
        
    avg_words_per_sent = len(words) / len(sentences)
    
    # Very simplified Flesch-like score
    # (Just a placeholder as we don't have a syllable counter yet)
    score = 206.835 - (1.015 * avg_words_per_sent)
    
    return {
        'reading_ease': max(0, min(100, score)),
        'avg_words_per_sentence': avg_words_per_sent
    }
