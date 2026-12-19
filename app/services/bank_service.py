from app.db.models import User, Account, Transaction
from app.core.logger import get_logger

logger = get_logger(__name__)

# account dhundhne ka chhota kaam
def find_account(db, number):
    return db.query(Account).filter(Account.account_number == number).first()

# 1. new account
def create_account(db, name, email, password):
    user = User(name=name, email=email, password=password)
    db.add(user)
    db.commit()
    account = Account(
        user_id=user.id,
        account_number=str(1000 + user.id),
        account_type="savings"
    )
    db.add(account)
    db.commit()

    logger.info(f"Account created: {account.account_number} | user {user.id} ({name})")
    return f"Account created. Account number: {account.account_number}"


# 2. account closed
def delete_account(db, number):
    account = find_account(db, number)
    if not account:
        return "Account not found."

    account.is_active = False
    db.commit()

    logger.info(f"Account closed: {number}")
    return f"Account {number} closed."


# 3. credit / debit ki request (paisa abhi nahi hilega)
def save_request(db, number, txn_type, amount, user_id, thread_id):
    account = find_account(db, number)

    if not account or not account.is_active:
        return "Account not found or closed."

    if txn_type == "debit" and account.balance < amount:
        return f"Insufficient balance. Balance: {account.balance}"

    db.add(Transaction(
        account_id=account.id,
        transaction_type=txn_type,
        amount=amount,
        status="pending",
        requested_by=user_id,
        thread_id=thread_id
    ))
    db.commit()

    logger.info(f"{txn_type} request: {amount} | account {account.account_number} | by user {user_id}")
    return "Request submitted. Please wait for admin approval."



# 5. admin approve or reject 
def decide(db, txn_id, admin_id, action):
    txn = db.query(Transaction).filter(Transaction.id == txn_id).first()

    if txn.status != "pending":
        return "Ye request pehle hi ho chuki hai."

    if txn.requested_by == admin_id:
        return "Apni request khud approve nahi kar sakte."

    txn.approved_by = admin_id

    if action == "reject":
        txn.status = "rejected"
    else:
        txn.status = "completed"
        account = db.query(Account).filter(Account.id == txn.account_id).first()

        if txn.transaction_type == "credit":
            account.balance = account.balance + txn.amount

        if txn.transaction_type == "debit":
            account.balance = account.balance - txn.amount

    db.commit()

    logger.info(f"Request {txn.status}: id={txn.id} | by admin {admin_id}")
    return f"Request {txn.status} ho gayi."


# 6. pending list 
def get_pending(db):
    return db.query(Transaction).filter(Transaction.status == "pending").all()


# 9. thread se pending request nikalo
def get_by_thread(db, thread_id):
    return db.query(Transaction).filter(
        Transaction.thread_id == thread_id,
        Transaction.status == "pending"
    ).first()