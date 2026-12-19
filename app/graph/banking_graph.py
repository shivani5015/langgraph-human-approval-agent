from typing import TypedDict, Literal
from langgraph.graph import StateGraph, START, END
from langgraph.types import interrupt
from langgraph.checkpoint.memory import MemorySaver

from app.db.session import SessionLocal
from app.services.gemini_services import understand_query, answer_question
from app.services import bank_service

# approve karne wala admin (requester se alag hona chahiye)
ADMIN_ID = 2


# ==================================
# STATE
# ==================================

class BankingState(TypedDict):
    question: str
    intent: str
    name: str
    email: str
    password: str
    account_number: str
    amount: float
    user_id: int
    thread_id: str
    human_decision: str
    reply: str


# ==================================
# NODE 1: Find Intent
# ==================================

def find_intent(state: BankingState) -> dict:

    # form se intent already aa gaya hai, to Gemini ko puchhne ki zarurat nahi
    if state.get("intent"):
        return {}

    result = understand_query(state["question"])

    return {
        "intent": result.get("intent")
    }


# ==================================
# NODE 2: Create Account
# ==================================

def create_node(state: BankingState) -> dict:
    if not state.get("name"):
        return {"reply": "Please use the Create Account page."}
    db = SessionLocal()
    reply = bank_service.create_account(
        db, state["name"], state["email"], state["password"]
    )
    db.close()

    return {
        "reply": reply
    }


# ==================================
# NODE 3: Delete Account
# ==================================

def delete_node(state: BankingState) -> dict:
    if not state.get("account_number"):
        return {"reply": "Please use the Close Account box."}
    db = SessionLocal()
    reply = bank_service.delete_account(db, state["account_number"])
    db.close()

    return {
        "reply": reply
    }


# ==================================
# NODE 4: Save Request
# ==================================

def save_request_node(state: BankingState) -> dict:
    if not state.get("account_number"):
        return {"reply": "Please use the Transaction page."}
    db = SessionLocal()
    reply = bank_service.save_request(
        db,
        state["account_number"],
        state["intent"],
        state["amount"],
        state["user_id"],
        state["thread_id"]
    )
    db.close()

    return {
        "reply": reply
    }


# ==================================
# NODE 5: Human Approval  (yahan graph rukta hai)
# ==================================

def human_approval(state: BankingState) -> dict:
    decision = interrupt("Approve this transaction?")

    return {
        "human_decision": decision
    }


# ==================================
# NODE 6: Approved
# ==================================

def approved_node(state: BankingState) -> dict:
    db = SessionLocal()
    txn = bank_service.get_by_thread(db, state["thread_id"])
    reply = bank_service.decide(db, txn.id, ADMIN_ID, "approve")
    db.close()

    return {
        "reply": reply
    }


# ==================================
# NODE 7: Rejected
# ==================================

def rejected_node(state: BankingState) -> dict:
    db = SessionLocal()
    txn = bank_service.get_by_thread(db, state["thread_id"])
    reply = bank_service.decide(db, txn.id, ADMIN_ID, "reject")
    db.close()

    return {
        "reply": reply
    }


# ==================================
# NODE 8: Answer
# ==================================

def answer_node(state: BankingState) -> dict:
    return {
        "reply": answer_question(state["question"])
    }


# ==================================
# CONDITIONAL ROUTING 1: intent se
# ==================================

def route_intent(
    state: BankingState
) -> Literal["create", "delete", "money", "answer"]:

    if state["intent"] == "create_account":
        return "create"

    if state["intent"] == "delete_account":
        return "delete"

    if state["intent"] in ["credit", "debit"]:
        return "money"

    return "answer"


# ==================================
# CONDITIONAL ROUTING 2: admin ke jawab se
# ==================================

def route_decision(
    state: BankingState
) -> Literal["approved", "rejected"]:

    if state["human_decision"] == "approve":
        return "approved"

    return "rejected"


# ==================================
# BUILD GRAPH
# ==================================

builder = StateGraph(BankingState)

builder.add_node("find_intent", find_intent)
builder.add_node("create_node", create_node)
builder.add_node("delete_node", delete_node)
builder.add_node("save_request_node", save_request_node)
builder.add_node("human_approval", human_approval)
builder.add_node("approved", approved_node)
builder.add_node("rejected", rejected_node)
builder.add_node("answer_node", answer_node)


# Edges
builder.add_edge(START, "find_intent")

# Conditional Edges 1
builder.add_conditional_edges(
    "find_intent",
    route_intent,
    {
        "create": "create_node",
        "delete": "delete_node",
        "money": "save_request_node",
        "answer": "answer_node"
    }
)

builder.add_edge("save_request_node", "human_approval")

# Conditional Edges 2
builder.add_conditional_edges(
    "human_approval",
    route_decision,
    {
        "approved": "approved",
        "rejected": "rejected"
    }
)

# End Edges
builder.add_edge("create_node", END)
builder.add_edge("delete_node", END)
builder.add_edge("approved", END)
builder.add_edge("rejected", END)
builder.add_edge("answer_node", END)


# ==================================
# COMPILE GRAPH
# ==================================

checkpointer = MemorySaver()
graph = builder.compile(checkpointer=checkpointer)