import random
import spacy
from spacy.training import Example
from training_sentences import TRAIN_SENTENCES

LABELS = ["required", "preferred", "eligibility", "duty", "step"]


def make_cats(label):
    return {"cats": {l: (1.0 if l == label else 0.0) for l in LABELS}}


# split the labeled data into train (80%) and a held out test set (20%)
data = TRAIN_SENTENCES[:]
random.seed(42)
random.shuffle(data)
split = int(len(data) * 0.8)
train_data, test_data = data[:split], data[split:]

# train a fresh classifier on the train portion
nlp = spacy.blank("en")
textcat = nlp.add_pipe("textcat")
for label in LABELS:
    textcat.add_label(label)
examples = [Example.from_dict(nlp.make_doc(t), make_cats(l)) for t, l in train_data]
optimizer = nlp.initialize(lambda: examples)
for _ in range(30):
    random.shuffle(examples)
    for ex in examples:
        nlp.update([ex], sgd=optimizer)

# evaluate on the test set
correct = 0
for text, label in test_data:
    doc = nlp(text)
    predicted = max(doc.cats, key=doc.cats.get)
    if predicted == label:
        correct += 1

accuracy = correct / len(test_data)
print(f"Held-out accuracy: {accuracy:.2f}")

# fail the build if the model gets noticeably worse
assert accuracy >= 0.5, f"Accuracy {accuracy:.2f} is below the 0.5 threshold!"
print("Model eval passed.")