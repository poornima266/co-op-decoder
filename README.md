# Co-op Decoder

A tool that reads a Drexel co-op job posting and breaks it down for you: it flags
deal-breakers, scores how well you fit, recommends which version of your resume to
send, and writes a short, grounded pitch for why you are a match.

## What it does

During co-op season you end up reading a lot of postings, and most of the work is the
same every time: is there a hidden deal-breaker, do I actually have the skills they
want, and which resume should I send. The Co-op Decoder does that triage in one step.

You paste a posting and it returns:

- **Red flags** , deal-breakers pulled out up front, like a posting that requires a
  car, is restricted to US citizens, or sets a GPA cutoff above yours.
- **A skills-fit score** , the skills the posting asks for, split into the ones you
  have and the ones you are missing, with a percentage.
- **A recommended resume** , it decides whether this posting is more of a software
  engineering, data, or security and AI role, and tells you which version to send.
- **Sentence labels** , every line of the posting tagged as a requirement, a
  preference, an eligibility rule, a duty, or an application step, so a wall of text
  becomes skimmable.
- **Requirement-to-resume matches** , it lines up what the posting asks for against
  your actual resume bullets and shows how strong each match is.
- **A fit pitch** , a short paragraph arguing why you fit, written using only your
  real resume bullets so it never makes things up.

Your past analyses are saved, and there is a login so the history is tied to an
account.

## Why I built this

I was applying to co-ops and wanted to stop re-reading every posting from scratch. I
also wanted one project that pulled together the range of things I have been learning:
classic rule-based logic, a trained classifier, semantic search, a retrieval-augmented
language model, a database, authentication, and a frontend. The decoder was a way to
build all of that into something I would actually use.

## How it works

The interesting part is that it uses four different techniques, each suited to a
different job:

1. **Keyword rules** for the red flags and the skills-fit score. Some checks are
   simple and should stay simple, so these are plain logic over the posting text and
   my profile.

2. **A spaCy text classifier** for labeling each sentence (requirement, preference,
   eligibility, duty, step). This was trained on hand-labeled example sentences.

3. **Sentence-transformer embeddings with cosine similarity** for matching the
   posting's requirements to my resume bullets by meaning, not by exact words, so
   "experience with containers" can match a bullet about Docker.

4. **Retrieval-augmented generation (RAG)** for the fit pitch. It retrieves my most
   relevant resume bullets and asks a language model to write the pitch using only
   those, with instructions not to invent any experience. That grounding is what keeps
   it honest.

On top of that, it has account support (passwords hashed with PBKDF2 and a salt,
sessions handled with JWT tokens, and protected endpoints that reject requests without
a valid token), and it stores every analysis and user in PostgreSQL.

## Testing and CI

The sentence classifier is evaluated honestly with an 80/20 train and test split, so
its accuracy is measured on examples it never trained on rather than on memorized
ones. This evaluation runs automatically through a GitHub Actions workflow on every
push, so a change that quietly breaks the classifier gets caught instead of slipping
in.

## Tech stack

Python, FastAPI, spaCy, sentence-transformers, scikit-learn, PostgreSQL, JWT and
PBKDF2 for auth, and a React (TypeScript) frontend. Containerized with Docker and
Docker Compose, with continuous integration through GitHub Actions.

## Deployment

The whole stack runs with Docker Compose: one container for the API and one for the
PostgreSQL database, wired together so the app can reach the database by name. Secrets
(the API key, the database password, and the JWT signing secret) are passed in through
an environment file and are never committed to the repository.

## Running it locally

Put your secrets in a `.env` file first:

```
ANTHROPIC_API_KEY=your-key
POSTGRES_PASSWORD=your-password
JWT_SECRET=any-long-random-string
```

Then bring up the backend and database together:

```bash
docker compose up --build
```

The API runs at `http://127.0.0.1:8000` (visit `/docs` for a built-in test page). For
the frontend, in the `frontend` folder:

```bash
npm install
npm run dev
```

and open the address it prints (usually `http://127.0.0.1:5173`).

## Challenges

The trickiest part was being honest about the classifier. On a small, hand-labeled
dataset it was easy to get a model that looked confident but had really just memorized
the training sentences, including a few it got confidently wrong. The fix was not a
cleverer model but a proper held-out evaluation plus the CI gate, so performance is
measured rather than assumed. It was a good lesson that a number only means something
if it comes from data the model has not seen.

Keeping the configuration separate from the logic also mattered. My profile, resume
versions, and skills list live in their own file, so the decoder can be pointed at a
different person without touching the detection code.

## Limitations

The profile, resume versions, and resume bullets are currently set up for one person,
so it is single-user by design rather than a general tool. The sentence classifier is
trained on a small set of examples, so it reflects those more than the full variety of
real postings. The red-flag and skills checks are deliberately simple rules, so they
catch the common cases rather than every edge case. And the fit score reflects keyword
and skill overlap, not real interview outcomes, so it is a guide, not a prediction.

## Where it could go next

I want to make it genuinely multi-user so anyone can upload their own resume and profile, expand
the classifier's training data, let it ingest a posting from a URL rather than pasted
text, and deploy it to the cloud so it runs as a live service.