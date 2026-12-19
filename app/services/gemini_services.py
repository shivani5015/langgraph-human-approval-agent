import json
from langchain_google_genai import ChatGoogleGenerativeAI
from app.core.config import settings
from app.core.logger import get_logger
from app.services.bank_info import BANK_INFO
from app.services.rag_service import search

logger = get_logger(__name__)

# Gemini model
llm = ChatGoogleGenerativeAI(
    model="gemini-3.5-flash-lite",
    google_api_key=settings.GEMINI_API_KEY
)


# naye model jawab list me bhejte hain, purane string me
def get_text(response):
    content = response.content

    if type(content) == list:
        content = "".join([c["text"] for c in content if "text" in c])

    return content.strip()


# 1. sawaal ka type pehchano
def understand_query(query):

    prompt = f"""
    Identify the intent of this banking query.

    Intents: create_account, delete_account, credit, debit,
             bank_info, account_info, complaint, unknown

    bank_info = bank ki policy, timing, charges, interest
    account_info = user ke apne balance ya transaction ka sawaal
    complaint = user ko koi problem hai, kuch kaam nahi kar raha, paisa atak gaya

    Return only JSON: {{"intent": "intent_name"}}

    Query: {query}
    """
    try:
        response = llm.invoke(prompt)
        content = get_text(response).replace("```json", "").replace("```", "")
        result = json.loads(content)
        result["source"] = "gemini"

        logger.info(f"Intent identified: {result.get('intent')}")
        return result

    except Exception as e:
        logger.error(f"Gemini error: {e}")

        # Gemini fail ho gaya - keyword par gir jao
        intent = guess_intent(query)
        logger.info(f"Fallback used, intent: {intent}")

        return {"intent": intent, "source": "fallback"}


# 2. sawaal ka jawab do
# use_rag = True  -> sirf matching chunk bhejo (naya tareeka)
# use_rag = False -> pura BANK_INFO bhejo (purana tareeka, tulna ke liye)
def answer_question(query, use_rag=True):

    if use_rag:
        chunks = search(query)

        # kuch match hi nahi hua to Gemini ko bulane ki zarurat nahi
        if len(chunks) == 0:
            logger.info("RAG: koi chunk nahi mila")
            return "I don't have that information, please call 1800-123-4567."

        info = "\n\n".join(chunks)
    else:
        info = BANK_INFO

    prompt = f"""
    You are Sampann Bank's assistant.
    Answer ONLY from the bank information below, in 2-3 simple lines.
    If the answer is not there, say: "I don't have that information, please call 1800-123-4567."

    Bank information:
    {info}

    Question: {query}
    """
    try:
        response = llm.invoke(prompt)
        logger.info(f"Question answered, rag={use_rag}, size={len(info)}")
        return get_text(response)

    except Exception as e:
        logger.error(f"Gemini error: {e}")
        return "Sorry, unable to answer right now."


# Gemini fail ho jaye to keyword se intent guess karo
def guess_intent(query):
    q = query.lower()

    if "kholna" in q or "open" in q or "naya account" in q or "create" in q:
        return "create_account"

    if "band" in q or "close" in q or "delete" in q:
        return "delete_account"

    if "jama" in q or "deposit" in q or "credit" in q:
        return "credit"

    if "nikal" in q or "withdraw" in q or "debit" in q:
        return "debit"

    if "minimum" in q or "interest" in q or "loan" in q or "timing" in q or "charge" in q:
        return "bank_info"

    if "balance" in q or "transaction" in q or "statement" in q:
        return "account_info"

    if "shikayat" in q or "complaint" in q or "problem" in q:
        return "complaint"

    return "unknown"