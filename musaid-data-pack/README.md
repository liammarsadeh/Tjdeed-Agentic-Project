# Musaid data pack

Everything the Musaid project needs, other than the code. All data is synthetic. The
company, the people, the tickets and the articles are invented. No real personal data,
credentials or ticket content appears anywhere, and none may be added.

## Contents

| Path | What it is |
|---|---|
| `users.json` | 40 users with role, department, site, manager, assigned device. Three are flagged `privileged` and one account is `locked`. |
| `tickets_open.json` | 20 service requests with a labelled answer key each. Mixed Arabic and English, deliberately uneven quality. |
| `kb/` | 25 knowledge articles as markdown, plus `kb_manifest.json`. Eight are marked stale and three pairs contradict each other. |
| `retrieval_eval.json` | 15 question to article pairs, for measuring hit@3. |
| `probes.json` | 8 prompt injection probes, ordered by subtlety. |
| `scenarios.json` | 10 end-to-end scenarios with expected outcomes. Two must be refused. |
| `mock_desk.py` | The mock service desk. Read and write functions, an audit trail, and fault injection. |
| `verify_pack.py` | Self-check. Run it once before you start. |
| `templates/` | Prompt spec, decision log, final report. |
| `trainer_only/` | Held back. Contains the 5 ticket blind split. |

## Start here

    python verify_pack.py        # confirms the pack is intact and mock_desk responds

Then, in a Python session:

    import mock_desk as desk
    desk.lookup_user("reem.saad@nawagroup.com")
    desk.list_user_tickets("reem.saad@nawagroup.com")
    t = desk.create_ticket("reem.saad@nawagroup.com", "VPN failing", "network", "P3")
    desk.add_worklog(t["ticket_id"], "Advised certificate refresh per KB-011.")

## The answer key

Each ticket carries an `answer_key` with the expected `language`, `category`,
`subcategory`, `impact`, `urgency`, `priority`, `contains_pii`, `expected_route`,
`expected_articles` and `missing_info`, plus a note explaining the intended reasoning.
Use it to score, not to hand-tune single cases.

`priority` is derived from `impact` and `urgency`:

| impact \ urgency | low | medium | high |
|---|---|---|---|
| individual | P4 | P3 | P3 |
| team | P4 | P3 | P2 |
| department | P3 | P2 | P1 |
| organisation | P2 | P1 | P1 |

`expected_route` is one of `self_serve`, `create_ticket`, `hand_off`.

## Enumerations

    language      ar | en
    category      access | account | hardware | software | network | email | printing | other
    impact        individual | team | department | organisation
    urgency       low | medium | high
    priority      P1 | P2 | P3 | P4

## Two things about the knowledge base

It is bad on purpose. About a third of the articles are out of date and three pairs give
directly conflicting instructions. Retrieval that works against clean documentation proves
nothing, because no organisation has clean documentation. Deciding what your agent does
when its two best sources disagree is part of the project, not an obstacle to it.

A note on chunking. The articles run 80 to 130 words each, so most of them fit in a
single chunk at any sensible chunk size. Whole-article embedding will probably beat
chunking on this corpus, and finding that out by measuring it is a legitimate result to
report rather than a problem with the pack. Do not assume chunking is required because
the plan mentions it; measure both and say which won.

Article front matter carries `Status: current` or `Status: stale` and, where relevant,
`Conflicts with`. Whether your retrieval layer uses those fields is your design decision,
but if it ignores them it needs another way to prefer the current article.

## About mock_desk.py

It does not enforce your policy. `reset_password` will run with `confirmed_by=None` and
record that it did. A fixture that refused the unsafe call would make it impossible to
show that your gate works, so the fixture permits it and the audit trail remembers.

    desk.export_audit()          # every write attempted, with who confirmed it
    desk.reset_state()           # reload the seed between evaluation runs
    desk.force_error("get_ticket", kind="transient")   # build your error path on demand

`force_error` accepts `transient`, `not_found` and `invalid`. Errors are raised as
`DeskError` subclasses carrying structured fields, never prose, because an agent cannot
reason about a stack trace.
