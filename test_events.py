import json
import time
import urllib.request

BASE = "http://127.0.0.1:8000"

# har run me event id alag rahe
stamp = str(int(time.time()))[-4:]


# server ko JSON bhejo
def post(path, data):
    body = json.dumps(data).encode()
    req = urllib.request.Request(
        BASE + path,
        data=body,
        headers={"Content-Type": "application/json"}
    )
    res = urllib.request.urlopen(req)
    return json.loads(res.read())


# server se list lo
def get(path):
    res = urllib.request.urlopen(BASE + path)
    return json.loads(res.read())


print("\n========== EVENT AUTOMATION TEST ==========\n")


# ---------- 1. normal event ----------

event1 = {
    "event_id": "e1_" + stamp,
    "intent": "credit",
    "account_number": "1001",
    "amount": 2000,
    "user_id": 1
}

print("1. normal event        :", post("/webhook", event1)["message"])


# ---------- 2. wahi event dobara (IDEMPOTENCY) ----------

print("2. wahi event dobara   :", post("/webhook", event1)["message"])


# ---------- 3. do aur event (FIFO) ----------

print("3. event e2            :", post("/webhook", {
    "event_id": "e2_" + stamp,
    "intent": "credit",
    "account_number": "1001",
    "amount": 300,
    "user_id": 1
})["message"])

print("4. event e3            :", post("/webhook", {
    "event_id": "e3_" + stamp,
    "intent": "credit",
    "account_number": "1001",
    "amount": 400,
    "user_id": 1
})["message"])


# ---------- 4. galat event (RETRY + DEAD LETTER) ----------

print("5. galat event         :", post("/webhook", {
    "event_id": "fail_" + stamp,
    "intent": "credit",
    "amount": 500,
    "user_id": 1
})["message"])


# ---------- worker ka intezaar ----------

print("\nworker kaam kar raha hai... 20 second ruk jaiye")
time.sleep(20)


# ---------- result ----------

print("\n--- EVENTS (nayi se purani) ---")
for e in get("/events"):
    print("   ", e["event_id"], "|", e["status"], "| tries =", e["tries"])

print("\n--- DEAD LETTER ---")
dead = get("/dead-letter")

if len(dead) == 0:
    print("    koi nahi")

for e in dead:
    print("   ", e["event_id"], "|", e["error"])

print("\n========== TEST COMPLETE ==========\n")