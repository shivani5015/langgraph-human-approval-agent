import random

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from langgraph.types import Command

from app.db.session import get_db
from app.services import bank_service
from app.graph.banking_graph import graph

from app.db.models import Event
from app.services import event_service

router = APIRouter()


# graph chalane ka chhota kaam
def run_graph(data):
    thread_id = "t-" + str(random.randint(1000, 9999))
    data["thread_id"] = thread_id

    config = {"configurable": {"thread_id": thread_id}}
    out = graph.invoke(data, config)

    return out["reply"]


# 1. naya account
@router.post("/create-account")
def create_account(data: dict):
    reply = run_graph({
        "question": "create account",
        "intent": "create_account",
        "name": data["name"],
        "email": data["email"],
        "password": data["password"]
    })
    return {"message": reply}


# 2. account band karo
@router.post("/close-account")
def close_account(data: dict):
    reply = run_graph({
        "question": "close account",
        "intent": "delete_account",
        "account_number": data["account_number"]
    })
    return {"message": reply}


# 3. credit / debit
@router.post("/transaction")
def transaction(data: dict):
    reply = run_graph({
        "question": f"{data['type']} {data['amount']} in account {data['account_number']}",
        "intent": data["type"],          
        "account_number": data["account_number"],
        "amount": float(data["amount"]),
        "user_id": int(data["user_id"])
    })
    return {"message": reply}


# 4. pending list
@router.get("/pending")
def pending(db: Session = Depends(get_db)):
    rows = bank_service.get_pending(db)

    result = []

    for r in rows:
        result.append({
            "id": r.id,
            "type": r.transaction_type,
            "amount": str(r.amount)
        })

    return result


# 5. approve / reject
@router.post("/decide")
def decide(data: dict, db: Session = Depends(get_db)):
    txn = bank_service.get_request(db, int(data["txn_id"]))

    config = {"configurable": {"thread_id": txn.thread_id}}
    out = graph.invoke(Command(resume=data["action"]), config)

    return {"message": out["reply"]}


# 6. chatbot
@router.post("/chat")
def chat(data: dict):
    config = {"configurable": {"thread_id": "chat1"}}

    out = graph.invoke({
        "question": data["question"],
        "user_id": int(data["user_id"]),
        "thread_id": "chat1"
    }, config)

    return {"reply": out["reply"]}


# 7. webhook - bahar se event aata hai
@router.post("/webhook")
def webhook(data: dict, db: Session = Depends(get_db)):
    message = event_service.save_event(db, data["event_id"], data)
    return {"message": message}


# 8. saare events
@router.get("/events")
def events(db: Session = Depends(get_db)):
    rows = db.query(Event).order_by(Event.id.desc()).limit(10).all()

    result = []

    for r in rows:
        result.append({
            "event_id": r.event_id,
            "status": r.status,
            "tries": r.tries,
            "error": r.error
        })

    return result


# 9. dead letter - jo fail ho gaye
@router.get("/dead-letter")
def dead_letter(db: Session = Depends(get_db)):
    rows = db.query(Event).filter(Event.status == "dead").all()

    result = []

    for r in rows:
        result.append({"event_id": r.event_id, "error": r.error})

    return result