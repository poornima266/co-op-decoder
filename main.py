from fastapi import FastAPI
from pydantic import BaseModel
from my_profile import MY_PROFILE, RESUME_VERSIONS, SKILL_VOCAB, RESUME_BULLETS
from sentence_transformers import SentenceTransformer, util
from litellm import completion
from dotenv import load_dotenv
import spacy
from db import init_db, save_check, get_history
from fastapi.middleware.cors import CORSMiddleware
from db import init_db, save_check, get_history, create_user, get_user
from fastapi import Depends, HTTPException
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from auth import hash_password, check_password, make_token, read_token

load_dotenv()

app = FastAPI() # fastapi creates an instance of the FastAPI class, which is the main entry point for our applicatio
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_methods=["*"],
    allow_headers=["*"],
)

security = HTTPBearer(auto_error=False)

def require_user(creds: HTTPAuthorizationCredentials = Depends(security)):
    # make sure the request carried a valid, unexpired token
    if creds is None:
        raise HTTPException(status_code=401, detail="Not logged in")
    username = read_token(creds.credentials)
    if username is None:
        raise HTTPException(status_code=401, detail="Invalid or expired token")
    return username

init_db()
sentence_nlp = spacy.load("sentence_classifier")
model = SentenceTransformer("all-MiniLM-L6-v2") # this line initializes a SentenceTransformer model using the "all-MiniLM-L6-v2" pre trained model, which is used for generating sentence embeddings for semantic similarity comparisons
bullet_embeddings = model.encode(RESUME_BULLETS) # this line encodes the predefined resume bullets into embeddings using the model's encode method, which converts the text into numerical representations that can be used for similarity comparisons

class Posting(BaseModel): #a pasted job posting comes in as a string
    text: str  #pydantic defines the shape of the data we expect to receive in the request body
# fastapi will automatically reject any requests that don't match this shap

class Credentials(BaseModel):
    username: str
    password: str

def find_red_flags(text, profile):
    t = text.lower() # convert the text to lowercase for cas
  
    flags = [] # initialize an empty list to store any red flags found in the text
    car_phrases = ["car required", "must have a car", "access to a vehicle",
                   "reliable transportation", "driver's license"]
    mentions_car = False

    for phrase in car_phrases: # iterate over each phrase in the car_phrases list
        if phrase in t: # check if the phrase is present in the job posting text
            mentions_car = True # if the phrase is found, set mentions_car to True
    if mentions_car and not profile["has_car"]: # if the job posting mentions a car requirement and the user's profile indicates they do not have a car
        flags.append("Mentions a car/driving requirement, and your profile says you have no car.")


    citizenship_phrases = ["us citizen", "u.s. citizen", "security clearance", "must be authorized to work"]
    mentions_citizenship = False
    for phrase in citizenship_phrases: # iterate over each phrase in the citizenship_phrases list
        if phrase in t: # check if the phrase is present in the job posting text
            mentions_citizenship = True # if the phrase is found, set mentions_citizenship to True
    if mentions_citizenship and not profile["us_citizen"]: # if the job posting mentions a citizenship requirement and the user's profile indicates they are not a US citizen
        flags.append("Mentions citizenship or a clearance requirement, double-check you qualify.")
     
    if "gpa" in t: # if the job posting mentions GPA
        flags.append("Mentions a GPA requirement, make sure it's at or below yours.") 

    return flags

def skill_fit(text, profile):
    t = text.lower() # convert the text to lowercase for case-insensitive matching

    wanted = []    # the skills the job posting is looking for
    have = []      # the ones you have
    missing = []   # the ones you don't have

    for skill in SKILL_VOCAB:
        if skill in t:                      # the posting mentions this skill
            wanted.append(skill)
            if skill in profile["skills"]:  # and you already have it
                have.append(skill)
            else:                           # the posting wants it, but you don't list it
                missing.append(skill)

    if len(wanted) > 0: # if the job posting mentions any skills from the SKILL_VOCAB
        score = round(100 * len(have) / len(wanted)) # calculate the percentage of wanted skills that the user has and round it to the nearest integer
    else: # if the job posting doesn't mention any skills from the SKILL_VOCAB
        score = 0 # set the score to 0 since there are no skills to compare

    return wanted, have, missing, score 

def pick_resume(text):
    t = text.lower()

    # count how many signal words each resume version has
    scores = {}  # initialize an empty dictionary to store the scores for each resume version
    for version in RESUME_VERSIONS: # iterate over each resume version in the RESUME_VERSIONS dictionary
        keywords = RESUME_VERSIONS[version] # get the list of keywords associated with the current resume version
        count = 0 # initialize a counter to keep track of how many keywords from the current resume version are found in the job posting text
        for word in keywords: # iterate over each keyword in the list of keywords for the current resume version
            count = count + t.count(word)   # count how many TIMES it appears, not just yes/no
        scores[version] = count # store the count of keywords found for the current resume version in the scores dictionary, with the resume version as the key and the count as the value

    # find the version with the highest count
    best = None # initialize a variable to keep track of the best resume version found so far
    best_count = -1 # initialize a variable to keep track of the highest count of keywords found for any resume version so far, starting with -1 to ensure that any positive count will be higher
    for version in scores: # iterate over each resume version in the scores dictionary
        if scores[version] > best_count: # check if the count of keywords found for the current resume version is greater than the highest count found so far
            best_count = scores[version] # update the highest count found so far to the count of keywords found for the current resume version
            best = version # update the best resume version found so far to the current resume version

    return best, scores # return the best resume version found and the scores dictionary containing the counts of keywords found for each resume version

def split_sentences(text):
    # turn the posting into a list of sentences
    rough = text.replace("\n", ". ")    # replace newlines with periods to treat them as sentence boundaries
    parts = rough.split(". ") # split the text into parts using ". " as the delimiter, which separates sentences based on periods followed by a space
    sentences = [] # initialize an empty list to store the cleaned sentences 
    for p in parts: # iterate over each part obtained from splitting the text
        p = p.strip() # remove leading and trailing whitespace from the current part
        if len(p) > 0: # check if the cleaned part is not empty (i.e., it contains some text)
            sentences.append(p) # add the cleaned part to the sentences list if it is not empty
    return sentences # return the list of cleaned sentences obtained from the job posting text

def classify_sentences(text):
    sentences = split_sentences(text)
    results = []
    for sentence in sentences:
        doc = sentence_nlp(sentence)
        scores = doc.cats   # a dict like {"required": 0.9, "preferred": 0.05, ...}

        # find the label with the highest score
        best_label = None
        best_score = -1
        for label in scores:
            if scores[label] > best_score:
                best_score = scores[label]
                best_label = label

        results.append({
            "sentence": sentence,
            "label": best_label,
            "confidence": round(best_score, 2),
        })
    return results

def quality_label(score):
    if score >= 0.45:
        return "strong"
    elif score >= 0.30:
        return "partial"
    else:
        return "weak"

def semantic_match(text): 
    """ this function takes a job posting text as input and returns a list of dictionaries 
    containing the best matching resume bullet for each sentence in the job posting, along with the similarity 
    score between the sentence and the bullet """

    sentences = split_sentences(text) # split the job posting text into individual sentences using the split_sentences function
    results = [] # initialize an empty list to store the results of the semantic matching process
    for sentence in sentences: # iterate over each sentence obtained from splitting the job posting text
        sentence_embedding = model.encode(sentence) # encode the current sentence into a numerical representation (embedding) using the model's encode method
        scores = util.cos_sim(sentence_embedding, bullet_embeddings)[0]  # compute the cosine similarity scores between the sentence embedding and the precomputed bullet embeddings using the util.cos_sim function, which measures how similar the sentence is to each resume bullet
        best_index = int(scores.argmax())  # find the index of the resume bullet with the highest similarity score to the current sentence by using the argmax method on the scores array, which returns the index of the maximum value
        best_score = float(scores[best_index])      # retrieve the highest similarity score corresponding to the best matching resume bullet using the best_index obtained in the previous step
        results.append({ # create a dictionary containing the requirement (sentence), best matching resume bullet, and similarity score, and append it to the results list
            "requirement": sentence, 
            "best_resume_bullet": RESUME_BULLETS[best_index],
            "similarity": round(best_score, 2),
            "match": quality_label(best_score),   
        })
    return results # return the list of dictionaries containing the best matching resume bullet for each sentence in the job posting, along with the similarity score between the sentence and the bullet

def retrieve_bullets(text, top_n=3):
    """RETRIEVE: find the top_n resume bullets most relevant to the whole posting."""
    posting_embedding = model.encode(text)
    scores = util.cos_sim(posting_embedding, bullet_embeddings)[0]

    # pair each bullet with its similarity score
    scored = []
    for i in range(len(RESUME_BULLETS)):
        scored.append((float(scores[i]), RESUME_BULLETS[i]))

    # sort highest score first, then keep the top_n bullets
    scored.sort(reverse=True)
    top = []
    for pair in scored[:top_n]:
        top.append(pair[1])   # pair[1] is the bullet text, pair[0] is its score
    return top


def generate_pitch(text, bullets):
    """AUGMENT + GENERATE: feed the posting + retrieved bullets to the LLM for a grounded fit summary."""
    # build the bullet list as text
    bullet_text = ""
    for b in bullets:
        bullet_text = bullet_text + "- " + b + "\n"

    # the prompt: strict instructions so it can't make things up
    prompt = (
        "You are helping a student decide if they fit a co-op posting.\n"
        "Using ONLY the resume bullets below, write 2-3 sentences on why the student is a fit.\n"
        "Do NOT invent any experience. If the bullets don't really match, say so honestly.\n\n"
        f"Job posting:\n{text}\n\n"
        f"Resume bullets:\n{bullet_text}"
    )

    response = completion(
        model="anthropic/claude-haiku-5-5",
        messages=[{"role": "user", "content": prompt}],
    )
    return response.choices[0].message.content

@app.get("/") # this decorator tells fastapi that this function should be called when a GET request is made to the root URL
def home():
     return {"status": "Co-op Decoder is running"} # this function returns a JSON response with a status message


@app.post("/analyze") # this decorator tells fastapi that this function should be called when a POST request is made to the /analyze URL
def analyze(posting: Posting, username: str = Depends(require_user)): # this function takes a Posting object as an argument, which is automatically parsed from the request body
    text = posting.text # extract the text from the Posting object
    red_flags = find_red_flags(text, MY_PROFILE) # call the find_red_flags function to check for any red flags in the job posting text based on the user's profile
    wanted, have, missing, score = skill_fit(text, MY_PROFILE) # call the skill_fit function to check for skill matches between the job posting text and the user's profile
    resume, resume_scores = pick_resume(text) # call the pick_resume function to determine the best resume version to use based on the job posting text
    matches = semantic_match(text)
    top_bullets = retrieve_bullets(text)
    pitch = generate_pitch(text, top_bullets)
    sentence_labels = classify_sentences(text)
    save_check(text, score, resume, red_flags)

    return { 
        "fit_score": score,
        "skills_wanted": wanted,
        "skills_matched": have,
        "skills_missing": missing,
        "recommended_resume": resume,
        "resume_scores": resume_scores,
        "red_flags": red_flags,
        "semantic_matches": matches,
        "retrieved_bullets": top_bullets,
        "fit_pitch": pitch,
        "sentence_labels": sentence_labels,
    }

@app.get("/history") # this decorator tells fastapi that this function should be called when a GET request is made to the /history URL
def history(username: str = Depends(require_user)): # this function retrieves the history of analyzed job postings from the database
    return get_history() # call the get_history function to fetch the history of analyzed job postings from the database and return it as a JSON response


@app.post("/register")
def register(creds: Credentials):
    if get_user(creds.username) is not None:
        return {"error": "username already taken"}
    create_user(creds.username, hash_password(creds.password))
    return {"message": "registered"}


@app.post("/login")
def login(creds: Credentials):
    user = get_user(creds.username)
    if user is None or not check_password(creds.password, user["password_hash"]):
        return {"error": "invalid username or password"}
    return {"token": make_token(creds.username)}