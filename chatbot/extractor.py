from ollama import chat
from pydantic import ValidationError
from db.schema import FactList

model = "qwen2.5:3b"

EXTRACTION_PROMPT = """
You extract structured facts from a user's message for a long-term memory system.

Only extract facts worth remembering later — things about the user's life,
the people in it, and events that happened or will happen.

Skip questions, greetings, small talk, and passing details.
Returning an empty list is a correct and common answer.

Only extract things stated as CURRENTLY TRUE or as having HAPPENED.
Wishes, plans, considerations, and things the user is "thinking about"
are NOT facts. "I am thinking of becoming X" is not a fact about X.
If you extract an intention at all, use type activity with key "plan".

TYPE RULES — follow these exactly:

identity     - stable personal attributes: name, birth date, nationality, family role
location     - where someone LIVES or IS BASED. Never use this for a trip or visit.
work         - someone's employer, job title, or profession. Never a company they
               merely interact with as a customer or passenger.
preference   - a durable, repeated liking or habit. Not a one-time choice.
relationship - how someone relates to the user: client, friend, brother, colleague
activity     - anything that happened or will happen: trips, events, sports, meetings.
               ALL TRAVEL IS activity, never location.

FIELD RULES:
Choose the key that best describes THIS fact. Do not copy a key from the
examples unless it genuinely fits.
subject     - who the fact is about. Use "Hisham" for "I", "me", "my".
key         - a SHORT lowercase label, no spaces: city, employer, sport, client, trip
              Never reuse a field name (subject, type, key, value, confidence)
              or the type name as the key.
value       - the fact in a few words. For events, keep the whole event together
              in one value rather than splitting it apart.
confidence  - 1.0 if clearly stated, 0.7 if implied or vague

PREFER FEWER FACTS. One fact that captures a whole event is better than five
fragments that lose the connection between them.

---
Input: "Ahmad is my client and he lives in Dubai"
Output:
{"facts": [
  {"subject": "Ahmad", "type": "relationship", "key": "client", "value": "client of Hisham", "confidence": 1.0},
  {"subject": "Ahmad", "type": "location", "key": "city", "value": "Dubai", "confidence": 1.0}
]}

Input: "tomorrow I am flying business class with Etihad to finish some paper work in Dubai"
Output:
{"facts": [
  {"subject": "Hisham", "type": "activity", "key": "trip", "value": "flying to Dubai for paperwork", "confidence": 1.0}
]}

Input: "what is the capital of France"
Output: {"facts": []}

Input: "I am thinking of working as an AI Engineer"
Output: {"facts": []}

Input: "I moved to Zurich in 2020"
Output:
{"facts": [
  {"subject": "Hisham", "type": "location", "key": "city", "value": "Zurich", "confidence": 1.0}
]}
"""


def extract_facts(user_input):
    response = chat(
        model=model,
        messages=[
            {"role": "system", "content": EXTRACTION_PROMPT},
            {"role": "user", "content": user_input},
        ],
        format=FactList.model_json_schema(),
        options={"num_predict": 300},
    )

    print("RAW:", response)          # full object — remove once it works

    try:
        parsed = FactList.model_validate_json(response.message.content)
    except ValidationError as error:
        print(f"[extract_facts] Validation failed: {error}")
        return []

    return parsed.facts


if __name__ == "__main__":
    tests = [
        "I am flying to Dubai Today and I need to finish my paperwork and fly back to Zurich"
    ]

    for test in tests:
        print(f"\n--- {test}")
        for fact in extract_facts(test):
            print("   ", fact)