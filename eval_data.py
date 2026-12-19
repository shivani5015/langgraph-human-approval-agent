# 10 labelled queries - # Saare 8 intent isme cover ho jate hain

TEST_QUERIES = [

    ("mujhe naya account kholna hai", "create_account"),
    ("mera account band kar do", "delete_account"),
    ("account me 5000 jama karne hai", "credit"),
    ("mujhe 2000 nikalne hai", "debit"),
    ("minimum balance kitna hona chahiye", "bank_info"),
    ("personal loan ka interest kitna hai", "bank_info"),
    ("mera balance kitna hai", "account_info"),
    ("meri last transactions dikhao", "account_info"),
    ("mera transaction nahi dikh raha", "complaint"),
    ("aaj mausam kaisa hai", "unknown"),

]