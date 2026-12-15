"""Day 6 experiment: see which sentences are closest in meaning."""
import config
from modules.embedding_manager import load_model, rank

model = load_model(config.EMBEDDING_MODEL)
print("Limit in word pieces:", model.max_seq_length)
print("Vector shape:", model.encode(["Attention is all you need."]).shape)

question = "How long did training take?"
sentences = [
    "The model was trained for 3.5 days on eight GPUs.",
    "The Transformer uses self-attention.",
    "I like mango juice in summer.",
]
print("\nQuestion:", question)
for score, sentence in rank(model, question, sentences):
    print(f"{score:.2f}  {sentence}")