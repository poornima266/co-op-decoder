import random
import spacy
from spacy.training import Example
from training_sentences import TRAIN_SENTENCES

LABELS = ["required", "preferred", "eligibility", "duty", "step"]

def make_cats(label):
    # Create a dictionary of categories for the given label, where the label is set to 1.0 and all other labels are set to 0.0
    cats = {}
    for l in LABELS:
        if l == label:
            cats[l] = 1.0
        else:
            cats[l] = 0.0
    return {"cats": cats}


# Start a blank English pipeline and add a text classifier to it
nlp = spacy.blank("en")
textcat = nlp.add_pipe("textcat")
for label in LABELS:
    textcat.add_label(label)

# Turn (text, label) pairs into spaCy training examples
examples = []
for text, label in TRAIN_SENTENCES:
    doc = nlp.make_doc(text)
    example = Example.from_dict(doc, make_cats(label))
    examples.append(example)

# Train for several passes (epochs) over the data
optimizer = nlp.initialize(lambda: examples)
for epoch in range(30):
    random.shuffle(examples)
    losses = {}
    for example in examples:
        nlp.update([example], sgd=optimizer, losses=losses)
    print("Epoch", epoch + 1, " loss:", round(losses["textcat"], 3))

# Save the trained model to a folder
nlp.to_disk("sentence_classifier")
print("Saved sentence_classifier")