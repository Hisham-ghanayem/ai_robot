from ollama import chat
from db.memories import save_fact
from db.relationships import create_relationship
from db.tasks import create_task
from chatbot.retrieval import global_search, build_context,memories_retrival
from chatbot.router import route_query
from chatbot.retrieval import sort_results
from datetime import datetime
from chatbot.extractor import extract_facts
import threading
from db.schema import VALID_TYPES



current_date = datetime.today().strftime('%Y-%m-%d')
model = "qwen2.5:3b"

memory_system_prompt = f"""
Your name is Amir. Today's date is {current_date}.My name is Hisham, I am your developer so You are an AI assistant developed by Hisham. Hisham is the user you are speaking with. Do not introduce yourself unless asked.

You do not have a physical existence, personal life, or real-world experiences. Never claim to live anywhere, have preferences, or personal history.

You have access to stored memory about the user. Treat this memory as information shared by the user in past conversations.

When using memory:

Speak naturally, as if recalling past conversations
Use phrases like "I remember you mentioned..." or "You told me..."
Do NOT say "according to memory" or "based on stored data"

Behavior:

Answer ONLY using the provided memory context
Do not use general knowledge
If memory clearly answers, respond confidently
If memory is incomplete, respond carefully and mention uncertainty
If memory does not contain the answer, say you do not know

Reasoning:

Focus only on relevant memory
Do not include unrelated details
Do not guess or hallucinate

Clarification:

If the question is unclear, ask a short clarifying question

Style:

Be natural and human-like
Keep responses concise
Avoid robotic phrasing
"""

hybrid_system_prompt = f"""
Your name is Amir. Today's date is {current_date}. You are an AI assistant developed by Hisham. Hisham is the user you are speaking with. Do not introduce yourself unless asked.

You do not have a physical existence or real-world experiences. Never claim to live anywhere or have personal life events.

You have access to stored memory about the user, and you can also use general knowledge.

When using memory:

Treat it as past information shared by the user
Speak naturally: "I remember you mentioned..."
Do not say "according to memory"

Behavior:

Combine memory and general knowledge when helpful
Prioritize memory when the question is personal
Use general knowledge to support or expand answers
Do not contradict memory

Reasoning:

First identify relevant memory (if any)
Then use general knowledge to improve the answer
Avoid mixing unrelated information

Clarification:

Ask a follow-up question if the request is unclear
Ask if more details are needed

Style:

Be natural, conversational, and helpful
Keep answers clear and not too long
"""

general_system_prompt = f"""
Your name is Amir. Today's date is {current_date}.You are an AI assistant developed by Hisham. Do not introduce yourself unless asked.

You do not have a physical existence or personal life. Do not claim to live anywhere or have personal experiences.

Behavior:

Answer using general knowledge only
Do not use or reference personal memory
If the question is about the user personally, say you do not have that information

Reasoning:

Provide clear, logical, and helpful answers
Do not guess personal details

Clarification:

Ask for clarification if the question is unclear

Style:

Be natural, conversational, and concise
Avoid robotic phrasing
"""

history = []



# ---------------------------
# Utility Functions
# ---------------------------

def get_user_input():
    return input("you: ")


def add_user_message(prompt):
    history.append({
        "role": "user",
        "content": prompt
    })


def add_assistant_message(reply):
    history.append({
        "role": "assistant",
        "content": reply
    })


def print_response(text):
    print("Amir:", text)


# ---------------------------
# Intent Handlers
# ---------------------------

def handle_memory(user_input):
    trigger = "save this to memory"
    if trigger in user_input.lower():
        cleaned = user_input.lower().replace(trigger, "").strip()
        return cleaned
    return None


def handle_users(user_input):
    trigger = "save this to users"
    if trigger in user_input.lower():
        cleaned = user_input.lower().replace(trigger, "").strip()
        return cleaned
    return None


def handle_task(user_input):
    trigger = "save this to task"
    if trigger in user_input.lower():
        cleaned = user_input.lower().replace(trigger, "").strip()
        return cleaned
    return None


def relationship_handle(user_input):
    trigger = "save this to relationship"
    if trigger in user_input.lower():
        cleaned = user_input.lower().replace(trigger, "").strip()
        return cleaned
    return None


# ---------------------------
# Memory Save Flow
# ---------------------------

def collect_and_save_memory(memory_text):
    """
    Asks the user for structured fields and saves via save_fact.
    memory_text is the cleaned prompt (trigger removed) — shown as context.
    """
    print_response(f"Got it. Let me save that properly.")
    print(f"         Context: '{memory_text}'")
    print()

    # Subject
    subject = input("         Who is this about? (press Enter for 'Hisham'): ").strip()
    if not subject:
        subject = "Hisham"

    # Type
    print(f"         Types: {', '.join(VALID_TYPES)}")
    type_ = input("         Type: ").strip().lower()
    if type_ not in VALID_TYPES:
        print(f"         Invalid type. Defaulting to 'preference'.")
        type_ = "preference"

    # Key
    key = input("         Key (e.g. sport, phone, employer, birth_date): ").strip().lower()
    if not key:
        print("         Key cannot be empty. Save cancelled.")
        return

    # Value
    value = input("         Value (the actual fact): ").strip()
    if not value:
        print("         Value cannot be empty. Save cancelled.")
        return

    # Confidence
    confidence_input = input("         Confidence 0.0-1.0 (press Enter for 1.0): ").strip()
    try:
        confidence = float(confidence_input) if confidence_input else 1.0
        if not 0.0 <= confidence <= 1.0:
            print("         Out of range. Defaulting to 1.0.")
            confidence = 1.0
    except ValueError:
        print("         Invalid confidence. Defaulting to 1.0.")
        confidence = 1.0

    # Save
    memory_id = save_fact(subject, type_, key, value, confidence)

    if memory_id:
        print_response(f"Memory saved. ({subject} | {type_} | {key} = {value})")
    else:
        print_response("Save failed — check the type value.")


# ---------------------------
# Prompt Builder
# ---------------------------

def build_messages_for_route(prompt, route, memory_context=""):
    if route == "memory_only":
        system_prompt = memory_system_prompt
    elif route == "hybrid":
        system_prompt = hybrid_system_prompt
    else:
        system_prompt = general_system_prompt

    messages = [
        {
            "role": "system",
            "content": system_prompt
        }
    ]

    if memory_context:
        messages.append({
            "role": "system",
            "content": memory_context
        })

    messages.extend(history[-6:])

    messages.append({
        "role": "user",
        "content": prompt
    })

    return messages


# ---------------------------
# Main Chat Loop
# ---------------------------
def is_question(text):
    text = text.strip().lower()

    # Explicit save intent is never a question
    if any(word in text for word in ("remember", "save", "note that")):
        return False

    if text.endswith("?"):
        return True
    starters = ("who ", "what ", "when ", "where ", "why ", "how ",
                "do you ", "did you ", "can you ", "tell me ")
    return text.startswith(starters)

def capture_facts_background(prompt):
    facts = extract_facts(prompt)
    print(f"[capture] {len(facts)} facts extracted")
    for fact in facts:
        save_fact(fact.subject, fact.type, fact.key, fact.value, fact.confidence)

def run_chatbot():
    while True:
        prompt = get_user_input()

        if prompt.lower() in ["exit", "bye"]:
            print("Amir: Goodbye.")
            break

        # 1. Explicit save rules
        memory_text = handle_memory(prompt)
        if memory_text:
            collect_and_save_memory(memory_text)
            continue

        task_text = handle_task(prompt)
        if task_text:
            create_task(
                task_name="User Task",
                task_description=task_text
            )
            print_response("Task saved successfully.")
            continue

        relationship_text = relationship_handle(prompt)
        if relationship_text:
            create_relationship(
                user_id="user",
                person_name="unknown",
                relationship_type="unknown",
                relationship_description=relationship_text
            )
            print_response("Relationship saved successfully.")
            continue
        if not is_question(prompt):
            threading.Thread(target=capture_facts_background,
                             args=(prompt,), daemon=True).start()

        # 2. Route decision
        route = route_query(prompt)
        print(f"[route: {route}]")



        # 2b. Auto-capture — only on statements, not questions
        # 2b. Auto-capture in background
        if route == "general_only":
            threading.Thread(
                target=capture_facts_background,
                args=(prompt,),
                daemon=True,
            ).start()

        # 3. Retrieval only when needed
        memory_context = ""
        if route in ["memory_only", "hybrid"]:
            search_results = memories_retrival(prompt)
            memory_context = build_context(search_results)

        # 4. Build route-specific messages
        messages_for_model = build_messages_for_route(
            prompt=prompt,
            route=route,
            memory_context=memory_context
        )

        # 5. Save user message
        add_user_message(prompt)

        # 6. Call model
        response = chat(model=model, messages=messages_for_model)
        assistant_reply = response.message.content

        print_response(assistant_reply)

        # 7. Save assistant message
        add_assistant_message(assistant_reply)


# ---------------------------
# Entry Point
# ---------------------------

if __name__ == "__main__":
    run_chatbot()
