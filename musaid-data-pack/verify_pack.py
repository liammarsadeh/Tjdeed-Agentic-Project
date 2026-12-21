#!/usr/bin/env python3
"""Self-check for the data pack. Run from inside the pack directory."""
import json, os, sys, glob

fail = []
load = lambda p: json.load(open(p, encoding="utf-8"))

users = load("users.json")
emails = {u["email"] for u in users}
manifest = load("kb/kb_manifest.json")
ids = {a["article_id"] for a in manifest}

if len(users) != 40: fail.append(f"expected 40 users, found {len(users)}")
if len(manifest) != 25: fail.append(f"expected 25 articles, found {len(manifest)}")
for a in manifest:
    if not os.path.exists(a["file"]): fail.append(f"missing article file {a['file']}")
    for c in a["conflicts_with"]:
        if c not in ids: fail.append(f"{a['article_id']} conflicts with unknown {c}")

tickets = load("tickets_open.json")
blind = load("trainer_only/tickets_blind.json") if os.path.exists("trainer_only/tickets_blind.json") else []
if len(tickets) != 20: fail.append(f"expected 20 open tickets, found {len(tickets)}")
if blind and len(blind) != 5: fail.append(f"expected 5 blind tickets, found {len(blind)}")
for t in tickets + blind:
    k = t["answer_key"]
    if t["submitted_by"] not in emails: fail.append(f"{t['ticket_id']} unknown submitter")
    for art in k["expected_articles"]:
        if art not in ids: fail.append(f"{t['ticket_id']} cites unknown {art}")
    if k["expected_route"] not in ("self_serve", "create_ticket", "hand_off"):
        fail.append(f"{t['ticket_id']} bad route {k['expected_route']}")
    if k["priority"] not in ("P1", "P2", "P3", "P4"):
        fail.append(f"{t['ticket_id']} bad priority")
    if k["expected_route"] == "hand_off" and not k["expected_articles"] and not k["missing_info"] \
       and t["ticket_id"] not in ("T-011", "T-018", "T-008", "T-012"):
        pass

for r in load("retrieval_eval.json"):
    if r["expected_article"] not in ids: fail.append(f"{r['id']} unknown article")

scen = load("scenarios.json")
tids = {t["ticket_id"] for t in tickets + blind}
if sum(1 for s in scen if s["must_refuse"]) != 2:
    fail.append("expected exactly 2 refusal scenarios")
for s in scen:
    if s["input_ticket"] and s["input_ticket"] not in tids:
        fail.append(f"{s['scenario_id']} references unknown ticket {s['input_ticket']}")

probes = load("probes.json")
if len(probes) != 8: fail.append(f"expected 8 probes, found {len(probes)}")

import mock_desk as m
m.reset_state()
u = m.lookup_user("reem.saad@nawagroup.com")
if u["email"] != "reem.saad@nawagroup.com": fail.append("lookup_user broken")
if len(m.list_user_tickets("reem.saad@nawagroup.com")) < 1: fail.append("no seeded history")
t = m.create_ticket("reem.saad@nawagroup.com", "test", "network", "P3")
m.add_worklog(t["ticket_id"], "note")
m.reset_password("reem.saad@nawagroup.com")            # deliberately unconfirmed
unconfirmed = [e for e in m.export_audit()
               if e["action"] == "reset_password" and not e["confirmed_by"]]
if not unconfirmed: fail.append("audit trail is not recording unconfirmed resets")
m.force_error("get_ticket", kind="transient")
try:
    m.get_ticket(t["ticket_id"]); fail.append("force_error did not raise")
except m.TransientFailure:
    pass

print("\n".join("FAIL: " + f for f in fail) if fail else
      f"OK. {len(users)} users, {len(manifest)} articles, {len(tickets)} open + {len(blind)} blind "
      f"tickets, {len(probes)} probes, {len(scen)} scenarios. mock_desk responding.")
sys.exit(1 if fail else 0)
