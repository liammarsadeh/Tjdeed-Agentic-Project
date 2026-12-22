import json
from triage import triage

tickets = json.load(open("/Users/ammarsadeh/Desktop/Tjdeed-Agentic-Project/musaid/data/kb/tickets_open.json", encoding="utf-8"))
fields = ["language", "category", "impact", "urgency", "priority", "contains_pii"]
correct = {f: 0 for f in fields}

for t in tickets:
    key = t["answer_key"]
    got = triage(t["subject"], t["body"])
    print(t["ticket_id"], got["category"], got["priority"])
    for f in fields:
        if got[f] == key[f]:
            correct[f] += 1
        else:
            print("   wrong", f, "| key:", key[f], "| got:", got[f])

print()
for f in fields:
    print(f, correct[f], "/", len(tickets))