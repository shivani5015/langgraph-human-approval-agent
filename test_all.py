import time

from langgraph.types import Command

from app.db.session import SessionLocal
from app.db.models import User, Account
from app.graph.banking_graph import graph
from app.services import bank_service
from app.services.bank_info import BANK_INFO
from app.services.gemini_services import understand_query, answer_question
from app.core.logger import get_logger, log_file

logger = get_logger("test_all")

# har run me email alag rahe isliye time ka number laga diya
stamp = str(int(time.time()))[-6:]
count = 0


# graph chalane ka chhota kaam
def run_graph(data):
    global count
    count = count + 1

    thread_id = "test-" + stamp + "-" + str(count)
    data["thread_id"] = thread_id

    config = {"configurable": {"thread_id": thread_id}}
    out = graph.invoke(data, config)

    return out["reply"], config


print("\n=============== SAMPANN BANK - FULL TEST ===============")
logger.info("TEST START")


# =========== 1. ACCOUNT CREATE ===========

print("\n--- ACCOUNT ---")

reply, _ = run_graph({
    "question": "create account",
    "intent": "create_account",
    "name": "Test User",
    "email": "user" + stamp + "@test.com",
    "password": "1234"
})
print("1.  create account (user)      :", reply)

reply, _ = run_graph({
    "question": "create account",
    "intent": "create_account",
    "name": "Test Admin",
    "email": "admin" + stamp + "@test.com",
    "password": "1234"
})
print("2.  create account (admin)     :", reply)


# database se id aur account number le lo
db = SessionLocal()
user = db.query(User).filter(User.email == "user" + stamp + "@test.com").first()
admin = db.query(User).filter(User.email == "admin" + stamp + "@test.com").first()
account = db.query(Account).filter(Account.user_id == user.id).first()

user_id = user.id
admin_id = admin.id
acc_no = account.account_number
db.close()

print("    user_id =", user_id, "| admin_id =", admin_id, "| account =", acc_no)


# =========== 2. CREDIT -> APPROVE ===========

print("\n--- CREDIT (approve) ---")

reply, config = run_graph({
    "question": "credit 5000",
    "intent": "credit",
    "account_number": acc_no,
    "amount": 5000,
    "user_id": user_id
})
print("3.  credit 5000 request        :", reply)

out = graph.invoke(Command(resume="approve"), config)
print("4.  admin approve              :", out["reply"])


# =========== 3. DEBIT -> REJECT ===========

print("\n--- DEBIT (reject) ---")

reply, config = run_graph({
    "question": "debit 1000",
    "intent": "debit",
    "account_number": acc_no,
    "amount": 1000,
    "user_id": user_id
})
print("5.  debit 1000 request         :", reply)

out = graph.invoke(Command(resume="reject"), config)
print("6.  admin reject               :", out["reply"])


# =========== 4. RULES (teeno block hone chahiye) ===========

print("\n--- RULES (teeno block hone chahiye) ---")

reply, config = run_graph({
    "question": "debit 99999",
    "intent": "debit",
    "account_number": acc_no,
    "amount": 99999,
    "user_id": user_id
})
print("7.  balance se zyada debit     :", reply)

reply, config = run_graph({
    "question": "debit 500",
    "intent": "debit",
    "account_number": acc_no,
    "amount": 500,
    "user_id": user_id
})
print("8.  debit 500 request          :", reply)

db = SessionLocal()
txn = bank_service.get_by_thread(db, config["configurable"]["thread_id"])

print("9.  khud approve karna         :", bank_service.decide(db, txn.id, user_id, "approve"))
print("10. admin approve              :", bank_service.decide(db, txn.id, admin_id, "approve"))
print("11. dobara approve karna       :", bank_service.decide(db, txn.id, admin_id, "approve"))
db.close()


# =========== 5. BALANCE ===========

print("\n--- BALANCE ---")

db = SessionLocal()
account = db.query(Account).filter(Account.account_number == acc_no).first()
print("12. final balance              :", account.balance, " (5000 jama - 500 nikala)")
db.close()


# =========== 6. ACCOUNT BAND ===========

print("\n--- ACCOUNT CLOSE ---")

reply, _ = run_graph({
    "question": "close account",
    "intent": "delete_account",
    "account_number": acc_no
})
print("13. close account              :", reply)

reply, _ = run_graph({
    "question": "credit 100",
    "intent": "credit",
    "account_number": acc_no,
    "amount": 100,
    "user_id": user_id
})
print("14. band account pe credit     :", reply)

db = SessionLocal()
closed = db.query(Account).filter(Account.account_number == acc_no).first()
print("15. history safe hai?          : row abhi bhi hai, is_active =", closed.is_active)
db.close()


# =========== 7. PENDING LIST ===========

print("\n--- PENDING ---")

db = SessionLocal()
print("16. pending requests           :", len(bank_service.get_pending(db)))
db.close()

print("\n--- CHATBOT ---")
print("17. bank info text             :", len(BANK_INFO), "characters loaded")

try:
    q1 = "minimum balance kitna hai"
    print("18. intent pehchano            :", understand_query(q1).get("intent"))
    print("19. RAG se jawab               :", answer_question(q1))
    print("20. pure document se jawab     :", answer_question(q1, use_rag=False))

    q2 = "credit card ka limit kitna hai"
    print("21. jo info me nahi hai        :", answer_question(q2))

except Exception as e:
    print("18. GEMINI ABHI NAHI CHAL RAHA :", str(e)[:70])


logger.info("TEST COMPLETE")
print("\n=============== TEST COMPLETE ===============")


# =========== PURA LOG SCREEN PAR ===========

print("\n=============== LOG FILE ===============")
print(log_file, "\n")
print(open(log_file).read())