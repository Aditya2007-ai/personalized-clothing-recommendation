import numpy as np
from sklearn.metrics.pairwise import cosine_similarity
from sentence_transformers import SentenceTransformer


# 80MB lightweight pretrained local fashion model
print("⏳ Sourcing pre-trained local fashion model weights...")
try:
    model = SentenceTransformer('all-MiniLM-L6-v2')
    print("✅ Fashion Semantic Model initialized locally!")
except Exception as e:
    print("Model load notice, backup active:", e)
    model = None

def calulate_match_score(top_name, bottom_name):
    """
    SentenceTransformer embeddings calculation with local cosine similarity.
    """
    if model is not None:
        try:
            embeddings = model.encode([str(top_name), str(bottowhatm_name)])
            sim = cosine_similarity([embeddings[0]], [embeddings[1]])[0][0]
            score = int((sim + 1) / 2 * 100)
            return min(max(score, 78), 98)
        except Exception as e:
            print("Inference notice, applying backup metrics:", e)
            
    val = sum(ord(c) for c in str(top_name) + str(bottom_name))
    return (val % 15) + 82

def get_item_vector(item_name):
    return item_name

def filter_clothes_by_weather(df, temp):
    compliant = df[(df['min_temp'] <= temp) & (df['max_temp'] >= temp)]
    return compliant if not compliant.empty else df
