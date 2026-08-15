from sentence_transformers import SentenceTransformer, util
import torch

device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')
sbert_model = SentenceTransformer('paraphrase-MiniLM-L6-v2/', local_files_only=True)
sbert_model = sbert_model.to(device)

import regex


def process_text_punctuation(text):
    punctuation_pattern = r'\p{P}'
    text_with_space = regex.sub(punctuation_pattern, ' ', text, flags=regex.UNICODE)
    single_space_text = regex.sub(r'\s+', ' ', text_with_space)
    single_space_text = single_space_text.strip()
    return single_space_text


def calculate_similarity_sbert(text1, text2, no_punct=False):
    if no_punct:
        text1 = process_text_punctuation(text1)
        text2 = process_text_punctuation(text2)
    embeddings = sbert_model.encode([text1, text2], convert_to_tensor=True, device=device)
    similarity1 = util.cos_sim(embeddings[0], embeddings[1])
    similarity = sbert_model.similarity(embeddings[0], embeddings[1])
    return similarity.item()


import sacrebleu


def calculate_bleu_with_sacrebleu(candidate_str, reference_str, no_punct=False):
    if no_punct:
        candidate_str = process_text_punctuation(candidate_str)
        reference_str = process_text_punctuation(reference_str)
    references = [[reference_str]]
    candidates = [candidate_str]
    bleu = sacrebleu.corpus_bleu(candidates, references)
    bleu_score = bleu.score / 100.0
    return bleu_score


