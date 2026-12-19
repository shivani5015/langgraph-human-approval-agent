from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from app.services.bank_info import BANK_INFO
from app.core.logger import get_logger

logger = get_logger(__name__)

# itne se kam score wala chunk bekaar hai
MIN_SCORE = 0.1


# ---------- 1. BANK_INFO ko tukdo me todo ----------
# har section (Account, Timing, Charges...) ek alag chunk ban jayega

CHUNKS = []

for part in BANK_INFO.split("\n\n"):
    part = part.strip()

    if part != "":
        CHUNKS.append(part)


# ---------- 2. sab chunks ko number me badlo ----------
# TF-IDF har chunk ko ek vector bana deta hai

vectorizer = TfidfVectorizer()
chunk_vectors = vectorizer.fit_transform(CHUNKS)

logger.info(f"RAG ready: {len(CHUNKS)} chunks")


# ---------- 3. score ke saath chunk dhundho ----------

def search_with_score(query, top_k=2):

    # sawaal ko bhi usi tarah vector banao
    query_vector = vectorizer.transform([query])

    # har chunk se kitna match hua (0 se 1 ke beech)
    scores = cosine_similarity(query_vector, chunk_vectors)[0]

    # score aur chunk ko jod ke rakh lo
    pairs = []

    for i in range(len(CHUNKS)):
        pairs.append((scores[i], CHUNKS[i]))

    # bade score pehle
    pairs.sort(reverse=True)

    # top_k me se jinka score MIN_SCORE se upar hai wahi lo
    found = []

    for score, chunk in pairs[:top_k]:
        if score > MIN_SCORE:
            found.append((score, chunk))

    return found


# ---------- 4. sirf chunk chahiye, score ke bina ----------

def search(query, top_k=2):

    found = []

    for score, chunk in search_with_score(query, top_k):
        found.append(chunk)

    return found