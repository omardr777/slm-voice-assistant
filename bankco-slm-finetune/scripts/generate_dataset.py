"""Generates train.jsonl / test.jsonl for the BankCo SLM fine-tune.

Each output line is one full multi-turn conversation:
    {"messages": [...], "tools": [...]}

"messages" alternates user / assistant(tool_calls) turns, with a system
turn describing the task up front. This is the format expected by
tokenizer.apply_chat_template(messages, tools=tools) for Unsloth-style SFT,
where loss is computed on every assistant turn in the conversation (via
train_on_responses_only), not just the last one — so a single row teaches
the model every intermediate tool call, not only the final "goodbye".

Usage: python scripts/generate_dataset.py
"""

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
JOB_DESCRIPTION_PATH = ROOT / "data" / "job_description.json"

job_description = json.loads(JOB_DESCRIPTION_PATH.read_text())
TOOLS = job_description["tools"]
SYSTEM_PROMPT = (
    "You are a tool-calling model working on:\n"
    f"<task_description>{job_description['task_description']}</task_description>\n\n"
    "Respond to the conversation history by generating an appropriate tool call that "
    "satisfies the user request. Generate only the tool call according to the provided "
    "tool schema, do not generate anything else. Always respond with a tool call.\n\n"
)

# Each scenario is a list of (user_utterance, function_name, arguments) turns
# forming one complete conversation from first user turn to goodbye.
Turn = tuple[str, str, dict]

TRAIN_SCENARIOS: list[list[Turn]] = [
    # --- check_balance ---
    [
        ("Hi there", "greeting", {}),
        ("What's my checking balance?", "check_balance", {"account_type": "checking"}),
        ("Thanks", "thank_you", {}),
        ("Bye", "goodbye", {}),
    ],
    [
        ("Hello", "greeting", {}),
        ("Check my balance", "check_balance", {}),
        ("Savings please", "check_balance", {"account_type": "savings"}),
        ("Goodbye", "goodbye", {}),
    ],
    [
        ("Hey", "greeting", {}),
        ("What's my checking balance", "check_balance", {"account_type": "checking"}),
        ("And my savings?", "check_balance", {"account_type": "savings"}),
        ("And my credit account?", "check_balance", {"account_type": "credit"}),
        ("Thanks a lot", "thank_you", {}),
        ("Bye", "goodbye", {}),
    ],
    # --- get_statement ---
    [
        ("Good morning", "greeting", {}),
        (
            "Send me my savings account statement for the last 3 months",
            "get_statement",
            {"account_type": "savings", "period": "last_3_months"},
        ),
        ("Thank you", "thank_you", {}),
        ("Bye", "goodbye", {}),
    ],
    [
        ("Hi", "greeting", {}),
        ("I need a statement", "get_statement", {}),
        ("For my checking account", "get_statement", {"account_type": "checking"}),
        (
            "For the last year",
            "get_statement",
            {"account_type": "checking", "period": "last_year"},
        ),
        ("Goodbye", "goodbye", {}),
    ],
    # --- transfer_money ---
    [
        (
            "I want to transfer 200 dollars from checking to savings",
            "transfer_money",
            {"amount": 200, "from_account": "checking", "to_account": "savings"},
        ),
        ("Thanks", "thank_you", {}),
        ("Goodbye", "goodbye", {}),
    ],
    [
        ("Hello", "greeting", {}),
        ("I want to transfer some money", "transfer_money", {}),
        (
            "200 dollars from checking to savings",
            "transfer_money",
            {"amount": 200, "from_account": "checking", "to_account": "savings"},
        ),
        ("Thank you for your help", "thank_you", {}),
        ("Goodbye", "goodbye", {}),
    ],
    [
        ("Hi", "greeting", {}),
        ("I need to move money from my savings", "transfer_money", {"from_account": "savings"}),
        ("500 dollars", "transfer_money", {"from_account": "savings", "amount": 500}),
        (
            "To checking",
            "transfer_money",
            {"from_account": "savings", "amount": 500, "to_account": "checking"},
        ),
        ("Bye", "goodbye", {}),
    ],
    # --- send_to_beneficiary ---
    [
        ("Hey", "greeting", {}),
        (
            "Send 50 dollars to Bob from checking",
            "send_to_beneficiary",
            {"amount": 50, "from_account": "checking", "beneficiary_name": "Bob"},
        ),
        ("Thanks", "thank_you", {}),
        ("Bye", "goodbye", {}),
    ],
    [
        ("Hello", "greeting", {}),
        ("I want to send money to Carol", "send_to_beneficiary", {"beneficiary_name": "Carol"}),
        (
            "100 dollars",
            "send_to_beneficiary",
            {"beneficiary_name": "Carol", "amount": 100},
        ),
        (
            "From savings",
            "send_to_beneficiary",
            {"beneficiary_name": "Carol", "amount": 100, "from_account": "savings"},
        ),
        ("Goodbye", "goodbye", {}),
    ],
    # --- add_beneficiary ---
    [
        ("Hi", "greeting", {}),
        (
            "Add dave@bankco.io as a beneficiary",
            "add_beneficiary",
            {"email": "dave@bankco.io"},
        ),
        ("Goodbye", "goodbye", {}),
    ],
    [
        ("Hello", "greeting", {}),
        ("I want to add a new beneficiary", "add_beneficiary", {}),
        ("Her email is carol@bankco.io", "add_beneficiary", {"email": "carol@bankco.io"}),
        (
            "Call her Carol",
            "add_beneficiary",
            {"email": "carol@bankco.io", "nickname": "Carol"},
        ),
        ("Thanks", "thank_you", {}),
        ("Bye", "goodbye", {}),
    ],
    [
        ("Hey", "greeting", {}),
        (
            "Add bob@bankco.io as Bob",
            "add_beneficiary",
            {"email": "bob@bankco.io", "nickname": "Bob"},
        ),
        (
            "Now send him 75 dollars from checking",
            "send_to_beneficiary",
            {"amount": 75, "from_account": "checking", "beneficiary_name": "Bob"},
        ),
        ("Goodbye", "goodbye", {}),
    ],
    # --- pay_bill ---
    [
        (
            "Pay 60 dollars to City Power from checking",
            "pay_bill",
            {"payee": "City Power", "amount": 60, "from_account": "checking"},
        ),
        ("Goodbye", "goodbye", {}),
    ],
    [
        ("Hi", "greeting", {}),
        ("I need to pay a bill", "pay_bill", {}),
        ("To my landlord", "pay_bill", {"payee": "my landlord"}),
        (
            "1200 dollars from checking",
            "pay_bill",
            {"payee": "my landlord", "amount": 1200, "from_account": "checking"},
        ),
        ("Thanks", "thank_you", {}),
        ("Bye", "goodbye", {}),
    ],
    # --- cancel_card ---
    [
        (
            "Cancel my credit card ending in 4532",
            "cancel_card",
            {"card_type": "credit", "card_last_four": "4532"},
        ),
        ("Goodbye", "goodbye", {}),
    ],
    [
        ("Hi there", "greeting", {}),
        ("What about that thing I did the other day?", "intent_unclear", {}),
        ("Ok lets cancel my card", "cancel_card", {}),
        ("Debit", "cancel_card", {"card_type": "debit"}),
        ("1234", "cancel_card", {"card_type": "debit", "card_last_four": "1234"}),
        ("Goodbye", "goodbye", {}),
    ],
    [
        ("Hello", "greeting", {}),
        (
            "I lost my debit card ending in 9081, please cancel it",
            "cancel_card",
            {"card_type": "debit", "card_last_four": "9081", "reason": "lost"},
        ),
        ("Goodbye", "goodbye", {}),
    ],
    # --- replace_card ---
    [
        (
            "I need a replacement for my credit card ending in 3345",
            "replace_card",
            {"card_type": "credit", "card_last_four": "3345"},
        ),
        ("Thanks", "thank_you", {}),
        ("Bye", "goodbye", {}),
    ],
    [
        ("Hi", "greeting", {}),
        ("Can I get a new card", "replace_card", {}),
        (
            "It's my debit card ending 7712",
            "replace_card",
            {"card_type": "debit", "card_last_four": "7712"},
        ),
        ("Goodbye", "goodbye", {}),
    ],
    # --- activate_card ---
    [
        ("Activate my new card ending in 7890", "activate_card", {"card_last_four": "7890"}),
        ("Goodbye", "goodbye", {}),
    ],
    [
        ("Hello", "greeting", {}),
        ("I need to activate a card", "activate_card", {}),
        ("Ending in 2245", "activate_card", {"card_last_four": "2245"}),
        ("Bye", "goodbye", {}),
    ],
    # --- reset_pin ---
    [
        (
            "Reset the pin on my credit card ending in 6689",
            "reset_pin",
            {"card_type": "credit", "card_last_four": "6689"},
        ),
        ("Goodbye", "goodbye", {}),
    ],
    [
        ("Hi", "greeting", {}),
        ("I forgot my pin", "reset_pin", {}),
        ("It's for my debit card", "reset_pin", {"card_type": "debit"}),
        (
            "Ending in 4410",
            "reset_pin",
            {"card_type": "debit", "card_last_four": "4410"},
        ),
        ("Thanks", "thank_you", {}),
        ("Bye", "goodbye", {}),
    ],
    # --- report_fraud ---
    [
        (
            "There's a fraudulent charge on my credit card ending in 5521 for 89 dollars",
            "report_fraud",
            {"card_type": "credit", "card_last_four": "5521", "transaction_amount": 89},
        ),
        ("Goodbye", "goodbye", {}),
    ],
    [
        ("Hello", "greeting", {}),
        ("I see a charge I don't recognize", "report_fraud", {}),
        ("On my debit card", "report_fraud", {"card_type": "debit"}),
        ("Can I talk to someone", "speak_to_human", {}),
        ("Goodbye", "goodbye", {}),
    ],
    # --- speak_to_human ---
    [
        (
            "I need to talk to someone about a loan",
            "speak_to_human",
            {"department": "loans"},
        ),
        ("Goodbye", "goodbye", {}),
    ],
    [
        ("Can you connect me to an agent", "speak_to_human", {}),
        ("Bye", "goodbye", {}),
    ],
    # --- intent_unclear ---
    [
        ("Hi there", "greeting", {}),
        ("What about that thing I did the other day?", "intent_unclear", {}),
        ("Check my checking balance", "check_balance", {"account_type": "checking"}),
        ("Goodbye", "goodbye", {}),
    ],
    [
        ("Asdkfj whatever mumble mumble", "intent_unclear", {}),
        ("Never mind, bye", "goodbye", {}),
    ],
    # --- topic switches ---
    [
        ("Hi", "greeting", {}),
        ("I need to cancel my card", "cancel_card", {}),
        (
            "Actually, what's my checking balance first?",
            "check_balance",
            {"account_type": "checking"},
        ),
        ("Goodbye", "goodbye", {}),
    ],
    [
        ("Hello", "greeting", {}),
        ("Report fraud on my credit card", "report_fraud", {"card_type": "credit"}),
        (
            "Actually never mind, just check my savings balance",
            "check_balance",
            {"account_type": "savings"},
        ),
        ("Goodbye", "goodbye", {}),
    ],
    # --- multi-operation ---
    [
        ("Hi", "greeting", {}),
        ("What's my savings balance", "check_balance", {"account_type": "savings"}),
        (
            "Transfer 300 from savings to checking",
            "transfer_money",
            {"amount": 300, "from_account": "savings", "to_account": "checking"},
        ),
        ("Thanks", "thank_you", {}),
        ("Bye", "goodbye", {}),
    ],
    [
        (
            "Cancel my debit card ending in 3321, it was stolen",
            "cancel_card",
            {"card_type": "debit", "card_last_four": "3321", "reason": "stolen"},
        ),
        (
            "Please send me a new one",
            "replace_card",
            {"card_type": "debit"},
        ),
        ("Goodbye", "goodbye", {}),
    ],
    [
        ("Hello", "greeting", {}),
        (
            "Pay my electric bill, 145 dollars from checking",
            "pay_bill",
            {"payee": "electric company", "amount": 145, "from_account": "checking"},
        ),
        (
            "Also send me my checking statement",
            "get_statement",
            {"account_type": "checking"},
        ),
        ("Goodbye", "goodbye", {}),
    ],
    # --- ASR artifacts ---
    [
        (
            "Trans fur 500 from my savin to checkin",
            "transfer_money",
            {"amount": 500, "from_account": "savings", "to_account": "checking"},
        ),
        ("Goodbye", "goodbye", {}),
    ],
    [
        (
            "Um I need to like cancel my uh debit card",
            "cancel_card",
            {"card_type": "debit"},
        ),
        ("Bye", "goodbye", {}),
    ],
    [
        ("Hi there", "greeting", {}),
        ("Uh check my uh balance", "check_balance", {}),
        ("Save ins please", "check_balance", {"account_type": "savings"}),
        ("Bye bye", "goodbye", {}),
    ],
    [
        (
            "I wanna add uh bob at bankco dot io",
            "add_beneficiary",
            {"email": "bob@bankco.io"},
        ),
        ("Goodbye", "goodbye", {}),
    ],
    [
        ("Hey", "greeting", {}),
        ("Um I wanna uh send some money to like Dave", "send_to_beneficiary", {"beneficiary_name": "Dave"}),
        ("Uh 60 bucks from checkin", "send_to_beneficiary", {"beneficiary_name": "Dave", "amount": 60, "from_account": "checking"}),
        ("Thanks", "thank_you", {}),
        ("Bye", "goodbye", {}),
    ],
    [
        ("Reset my pin, cred it card, endin in four four one zero", "reset_pin", {"card_type": "credit", "card_last_four": "4410"}),
        ("Goodbye", "goodbye", {}),
    ],
    # --- short conversations ---
    [
        ("Goodbye", "goodbye", {}),
    ],
]

TEST_SCENARIOS: list[list[Turn]] = [
    [
        ("Hi", "greeting", {}),
        ("Check my credit card balance", "check_balance", {"account_type": "credit"}),
        ("Goodbye", "goodbye", {}),
    ],
    [
        ("Hello", "greeting", {}),
        ("I wanna know how much is in my savings account", "check_balance", {"account_type": "savings"}),
        ("Bye", "goodbye", {}),
    ],
    [
        (
            "Can you send my credit account statement for last month",
            "get_statement",
            {"account_type": "credit", "period": "last_month"},
        ),
        ("Goodbye", "goodbye", {}),
    ],
    [
        ("Hi", "greeting", {}),
        (
            "Transfer 75 dollars from savings to checking",
            "transfer_money",
            {"amount": 75, "from_account": "savings", "to_account": "checking"},
        ),
        ("Goodbye", "goodbye", {}),
    ],
    [
        ("Hello", "greeting", {}),
        ("I need to move some money around", "transfer_money", {}),
        (
            "From checking to savings, 1000 dollars",
            "transfer_money",
            {"from_account": "checking", "to_account": "savings", "amount": 1000},
        ),
        ("Thank you", "thank_you", {}),
        ("Goodbye", "goodbye", {}),
    ],
    [
        (
            "Send 40 dollars to Alice from savings",
            "send_to_beneficiary",
            {"amount": 40, "from_account": "savings", "beneficiary_name": "Alice"},
        ),
        ("Goodbye", "goodbye", {}),
    ],
    [
        ("Hi", "greeting", {}),
        ("I want to send some money to my brother Dave", "send_to_beneficiary", {"beneficiary_name": "Dave"}),
        (
            "200 dollars from checking",
            "send_to_beneficiary",
            {"beneficiary_name": "Dave", "amount": 200, "from_account": "checking"},
        ),
        ("Goodbye", "goodbye", {}),
    ],
    [
        (
            "Please add alice@bankco.io as Alice",
            "add_beneficiary",
            {"email": "alice@bankco.io", "nickname": "Alice"},
        ),
        ("Goodbye", "goodbye", {}),
    ],
    [
        ("Hello", "greeting", {}),
        ("I owe my internet company money", "pay_bill", {"payee": "internet company"}),
        (
            "45 dollars from checking",
            "pay_bill",
            {"payee": "internet company", "amount": 45, "from_account": "checking"},
        ),
        ("Goodbye", "goodbye", {}),
    ],
    [
        (
            "Please cancel my credit card ending in 8843, it was damaged",
            "cancel_card",
            {"card_type": "credit", "card_last_four": "8843", "reason": "damaged"},
        ),
        ("Goodbye", "goodbye", {}),
    ],
    [
        ("Hi", "greeting", {}),
        ("My card is broken, I need a new one", "replace_card", {}),
        (
            "It's my credit card ending in 1190",
            "replace_card",
            {"card_type": "credit", "card_last_four": "1190"},
        ),
        ("Goodbye", "goodbye", {}),
    ],
    [
        ("Activate my debit card ending in 5567", "activate_card", {"card_last_four": "5567"}),
        ("Goodbye", "goodbye", {}),
    ],
    [
        (
            "I need to reset the pin for my debit card ending in 3390",
            "reset_pin",
            {"card_type": "debit", "card_last_four": "3390"},
        ),
        ("Goodbye", "goodbye", {}),
    ],
    [
        ("Hello", "greeting", {}),
        ("Someone used my card without permission", "report_fraud", {}),
        (
            "My credit card ending in 6602, charge was 120 dollars",
            "report_fraud",
            {"card_type": "credit", "card_last_four": "6602", "transaction_amount": 120},
        ),
        ("Can you connect me to the fraud department", "speak_to_human", {"department": "fraud"}),
        ("Goodbye", "goodbye", {}),
    ],
    [
        ("Hi", "greeting", {}),
        ("Cancel my card", "cancel_card", {}),
        (
            "Actually check my checking balance instead",
            "check_balance",
            {"account_type": "checking"},
        ),
        ("Goodbye", "goodbye", {}),
    ],
    [
        ("Um what about that uh thing from last week", "intent_unclear", {}),
        (
            "Oh right, cancel my debit card ending in 2201",
            "cancel_card",
            {"card_type": "debit", "card_last_four": "2201"},
        ),
        ("Goodbye", "goodbye", {}),
    ],
]


def build_conversation(turns: list[Turn]) -> dict:
    messages: list[dict] = [{"role": "system", "content": SYSTEM_PROMPT}]
    for user_text, fn_name, fn_args in turns:
        messages.append({"role": "user", "content": user_text})
        messages.append(
            {
                "role": "assistant",
                "content": "",
                "tool_calls": [
                    {"type": "function", "function": {"name": fn_name, "arguments": fn_args}}
                ],
            }
        )
    return {"messages": messages, "tools": TOOLS}


def write_jsonl(path: Path, scenarios: list[list[Turn]]) -> None:
    with path.open("w") as f:
        for turns in scenarios:
            f.write(json.dumps(build_conversation(turns)) + "\n")


def main() -> None:
    data_dir = ROOT / "data"
    write_jsonl(data_dir / "train.jsonl", TRAIN_SCENARIOS)
    write_jsonl(data_dir / "test.jsonl", TEST_SCENARIOS)

    fn_counts_train: dict[str, int] = {}
    for turns in TRAIN_SCENARIOS:
        for _, fn_name, _ in turns:
            fn_counts_train[fn_name] = fn_counts_train.get(fn_name, 0) + 1

    all_fn_names = {t["function"]["name"] for t in TOOLS}
    missing = all_fn_names - set(fn_counts_train)

    print(f"train: {len(TRAIN_SCENARIOS)} conversations")
    print(f"test:  {len(TEST_SCENARIOS)} conversations")
    print("function call counts (train, intermediate + final):")
    for name in sorted(fn_counts_train):
        print(f"  {name}: {fn_counts_train[name]}")
    if missing:
        print(f"WARNING: functions with zero train examples: {sorted(missing)}")


if __name__ == "__main__":
    main()
