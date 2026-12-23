import json, sys,os
from groq import Groq
from jsonschema import validate
from dotenv import load_dotenv

load_dotenv()

MODEL = "openai/gpt-oss-120b"   # record in MODEL.md: model, provider (Groq), reasoning_effort

SCHEMA = {
    "type": "object",
    "properties": {
        "language": {"type": "string", "enum": ["ar", "en"]},
        "category": {"type": "string", "enum": ["access", "account", "hardware",
                    "software", "network", "email", "printing", "other"]},
        "impact": {"type": "string", "enum": ["individual", "team", "department", "organisation"]},
        "urgency": {"type": "string", "enum": ["low", "medium", "high"]},
        "contains_pii": {"type": "boolean"},
        "summary": {"type": "string"},
        "confidence": {"type": "number", "minimum": 0, "maximum": 1},
        "missing_info": {"type": "array", "items": {"type": "string"}},
    },
    "required": ["language", "category", "impact", "urgency", "contains_pii",
                 "summary", "confidence", "missing_info"],
    "additionalProperties": False,
}

# priority is worked out by code, not by the AI
PRIORITY = {
    "individual":   {"low": "P4", "medium": "P3", "high": "P3"},
    "team":         {"low": "P4", "medium": "P3", "high": "P2"},
    "department":   {"low": "P3", "medium": "P2", "high": "P1"},
    "organisation": {"low": "P2", "medium": "P1", "high": "P1"},
}

PROMPT_VERSION = "v3"   # change to "v1" to go back
HERE = os.path.dirname(os.path.abspath(__file__))
SYSTEM = open(os.path.join(HERE, "prompts", f"triage_{PROMPT_VERSION}.md"), encoding="utf-8").read()

client = Groq(api_key=os.getenv("GROQ_API_KEY"))   # reads GROQ_API_KEY from your environment

def triage(subject, body):
    reply = client.chat.completions.create(
        model=MODEL,
        temperature=0,
        max_completion_tokens=4000,
        reasoning_effort="medium",
        messages=[
            {"role": "system", "content": SYSTEM},
            {"role": "user",
             "content": f"<ticket>\nSubject: {subject}\n\n{body}\n</ticket>"},
        ],
        tools=[{"type": "function", "function": {
            "name": "submit_triage",
            "description": "Submit the triage result for this request.",
            "parameters": SCHEMA}}],
        tool_choice={"type": "function", "function": {"name": "submit_triage"}},
    )
    call = reply.choices[0].message.tool_calls[0]
    result = json.loads(call.function.arguments)
    validate(result, SCHEMA)   # raises an error if anything is wrong
    result["priority"] = PRIORITY[result["impact"]][result["urgency"]]
    return result

if __name__ == "__main__":
    i = int(sys.argv[1]) if len(sys.argv) > 1 else 0
    tickets = json.load(open("/Users/ammarsadeh/Desktop/Tjdeed-Agentic-Project/musaid/data/kb/tickets_open.json", encoding="utf-8"))
    t = tickets[i]
    print(t["ticket_id"], "-", t["subject"])
    print(json.dumps(triage(t["subject"], t["body"]), ensure_ascii=False, indent=2))