
from sentence_transformers import SentenceTransformer
import numpy as np
import time

MODEL_NAME = "intfloat/multilingual-e5-small"

print("Loading E5 model on CPU...")
model = SentenceTransformer(MODEL_NAME, device="cpu")

texts = [
    "query: beginner friendly Flutter app with Firebase authentication",
    "passage: A Flutter application with Firebase authentication."
]

print("\nGenerating embeddings...")
start_time = time.time()

embeddings = model.encode(
    texts,
    normalize_embeddings=True,
    convert_to_numpy=True
)

elapsed_time = time.time() - start_time

print("\nModel loaded successfully!")
print("Embedding shape:", embeddings.shape)

similarity = np.dot(embeddings[0], embeddings[1])

print("Cosine similarity:", round(float(similarity), 4))
print("Encoding time:", round(elapsed_time, 3), "seconds")
