import csv
import time

from eval_data import TEST_QUERIES
from app.services.gemini_services import understand_query
from app.core.logger import get_logger

logger = get_logger("evaluate")

results = []
correct = 0
total = 0
errors = 0

print("\n=INTENT EVALUATION =")
print("Total queries:", len(TEST_QUERIES), "\n")

logger.info("Evaluation start")


# ---------- 1. har query chalao ----------

for query, expected in TEST_QUERIES:

    try:
        result = understand_query(query)
        got = result.get("intent")
        source = result.get("source")

    except Exception as e:
        got = "ERROR"
        source = "error"   
        errors = errors + 1
        print("API error:", str(e)[:60])

    total = total + 1

    if got == expected:
        correct = correct + 1
        mark = "OK  "
    else:
        mark = "FAIL"

    print(total, mark, "|", expected, "->", got, "|", source, "|", query)

    results.append([query, expected, got])

    # 3 error aa gaye - shayad quota khatam, aage mat chalo
    if errors >= 3:
        print("\n3 error aa gaye, test yahin rok diya.")
        break

    time.sleep(1)


# ---------- 2. overall result ----------

accuracy = correct / total * 100

print("\n--- RESULT ---")
print("Accuracy:", correct, "/", total, "=", round(accuracy, 1), "%")


# ---------- 3. har intent ka alag score ----------

print("\n--- INTENT WISE ---")

all_intents = ["create_account", "delete_account", "credit", "debit",
               "bank_info", "account_info", "complaint", "unknown"]

for intent in all_intents:

    right = 0
    count = 0

    for r in results:
        if r[1] == intent:
            count = count + 1

            if r[1] == r[2]:
                right = right + 1

    print(intent, ":", right, "/", count)


# ---------- 4. kahan galti hui ----------

print("\n--- GALTIYAN ---")

for r in results:
    if r[1] != r[2]:
        print("   ", r[1], "->", r[2], "|", r[0])


# - 5. CSV save -

f = open("eval_results.csv", "w", newline="", encoding="utf-8")

writer = csv.writer(f)
writer.writerow(["query", "expected", "got"])
writer.writerows(results)

f.close()

print("\nResult saved: eval_results.csv")

logger.info(f"Evaluation done: {correct}/{total} = {round(accuracy, 1)}%")
print("\n--EVALUATION COMPLETE--\n")