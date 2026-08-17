"""BankCo Voice Assistant — Text-based orchestrator (Stage 1).

Pairs a lightweight SLM client (OpenAI-compatible API) with a deterministic
orchestrator that handles slot elicitation, dialogue control, and simulated
backend execution.

Usage:
    python orchestrator.py --model model --port 11434 [--debug]
"""

import argparse
import json
import re
import time

import httpx
from openai import OpenAI

# ---------------------------------------------------------------------------
# Tools definition (14 banking functions)
# ---------------------------------------------------------------------------
TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "check_balance",
            "description": "Check the balance of a bank account",
            "parameters": {
                "type": "object",
                "properties": {
                    "account_type": {
                        "type": "string",
                        "enum": ["checking", "savings", "credit"],
                        "description": "Type of account to check balance for",
                    }
                },
                "required": [],
                "additionalProperties": False,
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_statement",
            "description": "Request an account statement to be sent to the user",
            "parameters": {
                "type": "object",
                "properties": {
                    "account_type": {
                        "type": "string",
                        "enum": ["checking", "savings", "credit"],
                        "description": "Type of account to get statement for",
                    },
                    "period": {
                        "type": "string",
                        "enum": ["last_month", "last_3_months", "last_year"],
                        "description": "Time period for the statement",
                    },
                },
                "required": [],
                "additionalProperties": False,
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "transfer_money",
            "description": "Transfer money between the user's own bank accounts",
            "parameters": {
                "type": "object",
                "properties": {
                    "amount": {
                        "type": "number",
                        "description": "Amount to transfer in dollars",
                    },
                    "from_account": {
                        "type": "string",
                        "enum": ["checking", "savings"],
                        "description": "Account to transfer money from",
                    },
                    "to_account": {
                        "type": "string",
                        "enum": ["checking", "savings"],
                        "description": "Account to transfer money to",
                    },
                },
                "required": [],
                "additionalProperties": False,
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "send_to_beneficiary",
            "description": "Send money to a beneficiary the user has already added",
            "parameters": {
                "type": "object",
                "properties": {
                    "amount": {"type": "number", "description": "Amount to send in dollars"},
                    "from_account": {
                        "type": "string",
                        "enum": ["checking", "savings"],
                        "description": "Account to send the money from",
                    },
                    "beneficiary_name": {
                        "type": "string",
                        "description": "Name or nickname of the beneficiary",
                    },
                },
                "required": [],
                "additionalProperties": False,
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "add_beneficiary",
            "description": "Add another BankCo customer as a beneficiary",
            "parameters": {
                "type": "object",
                "properties": {
                    "email": {"type": "string", "description": "Email address of the beneficiary"},
                    "nickname": {"type": "string", "description": "Friendly name for the beneficiary"},
                },
                "required": [],
                "additionalProperties": False,
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "list_beneficiaries",
            "description": "List the user's saved beneficiaries",
            "parameters": {
                "type": "object",
                "properties": {},
                "required": [],
                "additionalProperties": False,
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "cancel_card",
            "description": "Cancel and deactivate a bank card",
            "parameters": {
                "type": "object",
                "properties": {
                    "card_type": {
                        "type": "string",
                        "enum": ["credit", "debit"],
                        "description": "Type of card to cancel",
                    },
                    "card_last_four": {
                        "type": "string",
                        "description": "Last 4 digits of the card number",
                    },
                    "reason": {
                        "type": "string",
                        "enum": ["lost", "stolen", "damaged", "other"],
                        "description": "Reason for cancelling the card",
                    },
                },
                "required": [],
                "additionalProperties": False,
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "replace_card",
            "description": "Request a replacement card to be sent to the user",
            "parameters": {
                "type": "object",
                "properties": {
                    "card_type": {
                        "type": "string",
                        "enum": ["credit", "debit"],
                        "description": "Type of card to replace",
                    },
                    "card_last_four": {
                        "type": "string",
                        "description": "Last 4 digits of the card number",
                    },
                },
                "required": [],
                "additionalProperties": False,
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "activate_card",
            "description": "Activate a new card that was received in the mail",
            "parameters": {
                "type": "object",
                "properties": {
                    "card_last_four": {
                        "type": "string",
                        "description": "Last 4 digits of the card number to activate",
                    }
                },
                "required": [],
                "additionalProperties": False,
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "report_fraud",
            "description": "Report a fraudulent or unauthorized transaction on a card",
            "parameters": {
                "type": "object",
                "properties": {
                    "card_type": {
                        "type": "string",
                        "enum": ["credit", "debit"],
                        "description": "Type of card with fraudulent activity",
                    },
                    "card_last_four": {
                        "type": "string",
                        "description": "Last 4 digits of the card number",
                    },
                    "transaction_amount": {
                        "type": "number",
                        "description": "Amount of the fraudulent transaction in dollars",
                    },
                },
                "required": [],
                "additionalProperties": False,
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "reset_pin",
            "description": "Reset the PIN for a bank card",
            "parameters": {
                "type": "object",
                "properties": {
                    "card_type": {
                        "type": "string",
                        "enum": ["credit", "debit"],
                        "description": "Type of card to reset PIN for",
                    },
                    "card_last_four": {
                        "type": "string",
                        "description": "Last 4 digits of the card number",
                    },
                },
                "required": [],
                "additionalProperties": False,
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "pay_bill",
            "description": "Pay a bill to a company or service provider",
            "parameters": {
                "type": "object",
                "properties": {
                    "payee": {
                        "type": "string",
                        "description": "Name of the company or person to pay",
                    },
                    "amount": {
                        "type": "number",
                        "description": "Amount to pay in dollars",
                    },
                    "from_account": {
                        "type": "string",
                        "enum": ["checking", "savings"],
                        "description": "Account to pay from",
                    },
                },
                "required": [],
                "additionalProperties": False,
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "speak_to_human",
            "description": "Connect the user to a human customer service agent",
            "parameters": {
                "type": "object",
                "properties": {
                    "department": {
                        "type": "string",
                        "enum": ["general", "fraud", "loans", "technical"],
                        "description": "Department to connect to",
                    }
                },
                "required": [],
                "additionalProperties": False,
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "intent_unclear",
            "description": "Use when the user's intent cannot be determined from their message",
            "parameters": {
                "type": "object",
                "properties": {},
                "required": [],
                "additionalProperties": False,
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "greeting",
            "description": "User is greeting or starting the conversation",
            "parameters": {
                "type": "object",
                "properties": {},
                "required": [],
                "additionalProperties": False,
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "goodbye",
            "description": "User is ending the conversation",
            "parameters": {
                "type": "object",
                "properties": {},
                "required": [],
                "additionalProperties": False,
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "thank_you",
            "description": "User is expressing gratitude or thanks",
            "parameters": {
                "type": "object",
                "properties": {},
                "required": [],
                "additionalProperties": False,
            },
        },
    },
]

# ---------------------------------------------------------------------------
# Orchestrator constants (from design.md)
# ---------------------------------------------------------------------------
FUNCTION_REQUIRED_ARGS: dict[str, list[str]] = {
    "cancel_card": ["card_type", "card_last_four"],
    "replace_card": ["card_type", "card_last_four"],
    "activate_card": ["card_last_four"],
    "reset_pin": ["card_type", "card_last_four"],
    "transfer_money": ["amount", "from_account", "to_account"],
    "send_to_beneficiary": ["amount", "from_account", "beneficiary_name"],
    "add_beneficiary": ["email"],
    "list_beneficiaries": [],
    "check_balance": ["account_type"],
    "pay_bill": ["payee", "amount"],
    "get_statement": ["account_type"],
    "report_fraud": ["card_type"],
    "speak_to_human": [],
    "greeting": [],
    "goodbye": [],
    "thank_you": [],
    "intent_unclear": [],
}

INDIVIDUAL_SLOT_PROMPTS: dict[str, dict[str, str]] = {
    "cancel_card": {
        "card_type": "credit or debit",
        "card_last_four": "the last 4 digits",
        "reason": "the reason for cancellation",
    },
    "replace_card": {
        "card_type": "credit or debit",
        "card_last_four": "the last 4 digits",
    },
    "activate_card": {
        "card_last_four": "the last 4 digits of the card",
    },
    "reset_pin": {
        "card_type": "credit or debit",
        "card_last_four": "the last 4 digits",
    },
    "transfer_money": {
        "amount": "the amount",
        "from_account": "which account to transfer from",
        "to_account": "which account to transfer to",
    },
    "send_to_beneficiary": {
        "amount": "the amount",
        "from_account": "which account to send from",
        "beneficiary_name": "the beneficiary's name",
    },
    "add_beneficiary": {
        "email": "the beneficiary's email address",
    },
    "check_balance": {
        "account_type": "the account type (checking, savings, or credit)",
    },
    "pay_bill": {
        "payee": "who to pay",
        "amount": "the amount",
    },
    "get_statement": {
        "account_type": "the account type (checking, savings, or credit)",
    },
    "report_fraud": {
        "card_type": "credit or debit",
    },
}

ACCOUNT_ALIASES = {
    "checking": "checking",
    "checkin": "checking",
    "check in": "checking",
    "checking account": "checking",
    "savings": "savings",
    "saving": "savings",
    "saveings": "savings",
    "save ins": "savings",
    "savings account": "savings",
    "credit": "credit",
    "credit account": "credit",
}

SUCCESS_TEMPLATES: dict[str, str] = {
    "cancel_card": "Done. Your {card_type} card ending in {card_last_four} has been cancelled.",
    "replace_card": "Done. A new {card_type} card will arrive in 5-7 business days.",
    "activate_card": "Your card ending in {card_last_four} is now active.",
    "reset_pin": "Your PIN has been reset. You'll receive a new PIN by mail in 3-5 days.",
    "transfer_money": "Done. Transferred ${amount:.2f} from {from_account} to {to_account}.",
    "send_to_beneficiary": "Done. Sent ${amount:.2f} to {beneficiary_name} from {from_account}.",
    "add_beneficiary": "Done. Added {display_name} as a beneficiary.",
    "list_beneficiaries": "{beneficiary_summary}",
    "check_balance": "Your {account_type} balance is ${balance:.2f}.",
    "pay_bill": "Done. Paid ${amount:.2f} to {payee}.",
    "get_statement": "I'm sending your {account_type} statement to your registered email.",
    "report_fraud": "I've flagged your {card_type} card for review. Our fraud team will contact you within 24 hours.",
    "speak_to_human": "Connecting you to an agent now. Please hold.",
    "greeting": "Hello! Welcome to BankCo. How can I help you today?",
    "goodbye": "Goodbye! Thanks for calling BankCo.",
    "thank_you": "You're welcome! Is there anything else I can help with?",
}


# ---------------------------------------------------------------------------
# SLM Client — stateless wrapper around an OpenAI-compatible endpoint
# ---------------------------------------------------------------------------

SYSTEM_PROMPT = {
    "role": "system",
    "content": (
        "You are a tool-calling model working on:\n"
        "<task_description>You are a voice assistant for BankCo, a retail bank. "
        "The user input is automatically transcribed speech from an ASR system, so "
        "it may contain transcription errors, homophones, filler words, or unusual "
        "phrasings. Parse the user's request and return the appropriate function call "
        "despite any transcription artifacts. If you can identify the intent, call the "
        "matching function. Extract any mentioned argument values; omit arguments not "
        "mentioned. If you cannot understand what the user wants, call intent_unclear(). "
        "Use conversation history to understand context from previous turns.</task_description>\n\n"
        "Respond to the conversation history by generating an appropriate tool call that "
        "satisfies the user request. Generate only the tool call according to the provided "
        "tool schema, do not generate anything else. Always respond with a tool call.\n\n"
    ),
}

MAX_CONTEXT_MESSAGES = 8


class SLMClient:
    """Lightweight client for a llama.cpp / Ollama / vLLM / remote server."""

    def __init__(self, model_name: str, api_key: str, base_url: str):
        self.model_name = model_name
        self.last_latency_ms = 0.0
        self.client = OpenAI(
            base_url=base_url,
            api_key=api_key,
        )

    def invoke(self, conversation_history: list[dict]) -> dict | str:
        """Send *full* conversation history to the SLM and return a parsed
        function-call dict ``{"name": ..., "arguments": ...}`` or an error
        string if no valid tool call could be extracted.
        """
        messages = [SYSTEM_PROMPT] + conversation_history[-MAX_CONTEXT_MESSAGES:]

        started = time.perf_counter()
        try:
            chat_response = self.client.chat.completions.create(
                model=self.model_name,
                messages=messages,
                temperature=0,
                tools=TOOLS,
                tool_choice="required",
                extra_body={"chat_template_kwargs": {"enable_thinking": False}},
            )
        finally:
            self.last_latency_ms = (time.perf_counter() - started) * 1000
        response = chat_response.choices[0].message

        # --- Path A: proper tool_calls in the response ---
        if response.tool_calls:
            fn = response.tool_calls[0].function
            arguments = fn.arguments
            if isinstance(arguments, str):
                arguments = json.loads(arguments)
            return {"name": fn.name, "arguments": arguments}

        # --- Path B: model returned JSON in content (fallback) ---
        if response.content:
            try:
                parsed = json.loads(response.content.strip())
                if "name" in parsed:
                    args = parsed.get("arguments", parsed.get("parameters", {}))
                    if isinstance(args, str):
                        args = json.loads(args)
                    return {"name": parsed["name"], "arguments": args}
            except (json.JSONDecodeError, KeyError):
                pass

        return f"No valid tool call in SLM response, model returned {response}"


class BackendError(Exception):
    """Raised when a banking backend call can't be satisfied — missing
    account/card, insufficient funds, an already-cancelled card, etc.
    Caught by the orchestrator and turned into a clarifying response."""


class BankingAPIClient:
    """Thin client for the real BankCo FastAPI backend.

    Logs in once at construction time and reuses the token for the whole
    session — mirrors a real banking IVR, where the caller authenticates
    once (e.g. via PIN) before reaching the conversational part.
    """

    def __init__(self, base_url: str, username: str, password: str, access_token: str | None = None):
        self.http = httpx.Client(base_url=base_url, timeout=10)
        if access_token:
            self.set_access_token(access_token)
        else:
            response = self.http.post(
                "/auth/login", data={"username": username, "password": password}
            )
            response.raise_for_status()
            self.set_access_token(response.json()["access_token"])

    def set_access_token(self, access_token: str) -> None:
        """Use the browser's authenticated user for subsequent backend calls."""
        self.http.headers["Authorization"] = (
            access_token if access_token.lower().startswith("bearer ") else f"Bearer {access_token}"
        )

    @staticmethod
    def _raise_for_status(response: httpx.Response) -> None:
        if response.status_code == 401:
            raise BackendError("your BankCo session has expired; please sign in again")
        response.raise_for_status()

    def _find_account_id(self, account_type: str) -> int:
        response = self.http.get("/accounts", params={"type": account_type})
        self._raise_for_status(response)
        accounts = response.json()
        if not accounts:
            raise BackendError(f"no {account_type} account on file")
        return accounts[0]["id"]

    def _find_card_id(self, card_type: str | None, card_last_four: str | None) -> int:
        params = {}
        if card_type is not None:
            params["type"] = card_type
        if card_last_four is not None:
            params["last_four"] = card_last_four
        response = self.http.get("/cards", params=params)
        self._raise_for_status(response)
        cards = response.json()
        if not cards:
            raise BackendError("no matching card on file")
        return cards[0]["id"]

    def _post(self, path: str, json_body: dict | None = None) -> dict:
        response = self.http.post(path, json=json_body or {})
        if response.status_code == 401:
            raise BackendError("your BankCo session has expired; please sign in again")
        if response.status_code >= 400:
            raise BackendError(response.json().get("detail", "backend request failed"))
        return response.json()

    def check_balance(self, account_type: str) -> dict:
        response = self.http.get("/accounts", params={"type": account_type})
        self._raise_for_status(response)
        accounts = response.json()
        if not accounts:
            raise BackendError(f"no {account_type} account on file")
        return {"balance": accounts[0]["balance"]}

    def get_statement(self, account_type: str, period: str | None) -> dict:
        account_id = self._find_account_id(account_type)
        self._post(
            f"/accounts/{account_id}/statement",
            {"period": period or "last_month"},
        )
        return {}

    def transfer_money(self, amount: float, from_account: str, to_account: str) -> dict:
        from_id = self._find_account_id(from_account)
        to_id = self._find_account_id(to_account)
        self._post(
            "/transactions",
            {"type": "transfer", "amount": amount, "from_account_id": from_id, "to_account_id": to_id},
        )
        return {}

    def list_beneficiaries(self) -> list[dict]:
        response = self.http.get("/beneficiaries")
        self._raise_for_status(response)
        return response.json()

    def add_beneficiary(self, email: str, nickname: str | None) -> dict:
        return self._post("/beneficiaries", {"email": email, "nickname": nickname})

    def send_to_beneficiary(
        self, amount: float, from_account: str, beneficiary_name: str
    ) -> dict:
        beneficiaries = self.list_beneficiaries()
        requested = beneficiary_name.strip().lower()
        beneficiary = next(
            (
                item
                for item in beneficiaries
                if requested
                in {
                    (item.get("nickname") or "").strip().lower(),
                    (item.get("email") or "").strip().lower(),
                    (item.get("email") or "").split("@", 1)[0].strip().lower(),
                }
            ),
            None,
        )
        if beneficiary is None:
            raise BackendError(f"no beneficiary named {beneficiary_name} on file")

        from_id = self._find_account_id(from_account)
        self._post(
            "/transactions",
            {
                "type": "beneficiary_transfer",
                "amount": amount,
                "from_account_id": from_id,
                "beneficiary_id": beneficiary["id"],
            },
        )
        return {
            "beneficiary_name": beneficiary.get("nickname") or beneficiary.get("email"),
        }

    def pay_bill(self, payee: str, amount: float, from_account: str | None) -> dict:
        from_id = self._find_account_id(from_account or "checking")
        self._post(
            "/transactions",
            {"type": "bill_payment", "amount": amount, "from_account_id": from_id, "payee": payee},
        )
        return {}

    def cancel_card(self, card_type: str, card_last_four: str, reason: str | None) -> dict:
        card_id = self._find_card_id(card_type, card_last_four)
        self._post(f"/cards/{card_id}/cancel", {"reason": reason})
        return {}

    def replace_card(self, card_type: str, card_last_four: str) -> dict:
        card_id = self._find_card_id(card_type, card_last_four)
        self._post(f"/cards/{card_id}/replace")
        return {}

    def activate_card(self, card_last_four: str) -> dict:
        card_id = self._find_card_id(None, card_last_four)
        self._post(f"/cards/{card_id}/activate")
        return {}

    def reset_pin(self, card_type: str, card_last_four: str) -> dict:
        card_id = self._find_card_id(card_type, card_last_four)
        self._post(f"/cards/{card_id}/reset-pin")
        return {}

    def report_fraud(self, card_type: str, card_last_four: str | None, transaction_amount: float | None) -> dict:
        card_id = self._find_card_id(card_type, card_last_four)
        self._post(f"/cards/{card_id}/fraud-reports", {"transaction_amount": transaction_amount})
        return {}


# ---------------------------------------------------------------------------
# Text Orchestrator
# ---------------------------------------------------------------------------
class TextOrchestrator:
    """Deterministic dialogue manager sitting between the user and the SLM."""

    def __init__(
        self,
        slm_client: SLMClient,
        backend: BankingAPIClient,
        debug: bool = False,
    ):
        self.slm = slm_client
        self.backend = backend
        self.debug = debug
        self.conversation_history: list[dict] = []
        self.last_timings: dict[str, float] = {}

    def process_utterance(self, transcript: str) -> str | None:
        """Full turn: user text in -> bot response out."""
        # 0. Exit if the user wants to quit
        if transcript.lower() in ("quit", "exit"):
            return None

        # 1. Append user turn
        self.conversation_history.append({"role": "user", "content": transcript})

        # 2. Call SLM
        turn_started = time.perf_counter()
        function_call = self._deterministic_function_call(transcript)
        if function_call is None:
            function_call = self.slm.invoke(self.conversation_history)
        self.last_timings = {"slm_ms": self.slm.last_latency_ms}

        if self.debug:
            print(f"  [DEBUG] SLM returned: {function_call}")

        # 3. If the SLM failed to return a valid call, treat as unclear
        if isinstance(function_call, str):
            self.conversation_history.append({"role": "assistant", "content": ""})
            return self.generate_clarification_response()

        function_call = self.normalize_function_call(function_call)

        # 4. Record assistant turn in history (tool_calls format)
        args_str = (
            json.dumps(function_call["arguments"])
            if isinstance(function_call["arguments"], dict)
            else function_call["arguments"]
        )
        tool_call_msg = {
            "role": "assistant",
            "tool_calls": [
                {
                    "id": str(len(self.conversation_history)),
                    "type": "function",
                    "function": {
                        "name": function_call["name"],
                        "arguments": args_str,
                    },
                }
            ],
        }
        self.conversation_history.append(tool_call_msg)

        # 5. Route through orchestrator logic — None signals end of conversation
        response = self.handle_function_call(function_call)
        self.last_timings["orchestrator_total_ms"] = (time.perf_counter() - turn_started) * 1000
        return response

    def reset(self) -> None:
        self.conversation_history = []

    @staticmethod
    def _deterministic_function_call(transcript: str) -> dict | None:
        normalized = transcript.lower()
        if "beneficiar" in normalized and re.search(r"\b(list|show|who)\b", normalized):
            return {"name": "list_beneficiaries", "arguments": {}}
        return None

    def normalize_function_call(self, function_call: dict) -> dict:
        """Repair harmless cross-turn argument names from the small SLM."""
        arguments = dict(function_call.get("arguments") or {})
        for key in ("account_type", "from_account", "to_account"):
            if key not in arguments or arguments[key] is None:
                continue
            value = str(arguments[key]).strip().lower()
            arguments[key] = ACCOUNT_ALIASES.get(value)

        if function_call.get("name") == "send_to_beneficiary":
            if arguments.get("beneficiary_name") is None:
                nickname = arguments.get("nickname")
                email = arguments.get("email")
                if nickname:
                    arguments["beneficiary_name"] = nickname
                elif email and "@" in email:
                    arguments["beneficiary_name"] = email.split("@", 1)[0]
        return {**function_call, "arguments": arguments}

    def handle_function_call(self, function_call: dict) -> str | None:
        name = function_call["name"]
        arguments = function_call.get("arguments", {})

        if name == "goodbye":
            self.reset()
            return None

        if name == "intent_unclear":
            response = self.generate_clarification_response()
            self.reset()
            return response

        # Check for missing required args
        missing = self.get_missing_args(name, arguments)
        if missing:
            return self.generate_slot_elicitation(name, missing, arguments)

        # All slots filled — execute
        return self.execute_and_respond(name, arguments)

    def get_missing_args(self, function_name: str, arguments: dict) -> list[str]:
        required = FUNCTION_REQUIRED_ARGS.get(function_name, [])
        return [arg for arg in required if arguments.get(arg) is None]

    def generate_clarification_response(self) -> str:
        capabilities = [
            "check your balance",
            "transfer money",
            "cancel or replace cards",
            "pay bills",
            "report fraud",
            "or connect you to an agent",
        ]
        return (
            "I didn't quite understand that. Could you tell me what you need? "
            f"I can help you {', '.join(capabilities)}."
        )

    def generate_slot_elicitation(
        self, function: str, missing_args: list[str], current_args: dict
    ) -> str:
        individual = INDIVIDUAL_SLOT_PROMPTS.get(function, {})
        questions = [
            individual.get(arg, f"the {arg.replace('_', ' ')}") for arg in missing_args
        ]
        if len(questions) == 1:
            return f"Could you provide {questions[0]}?"
        return f"Could you provide {', '.join(questions[:-1])}, and {questions[-1]}?"

    def execute_and_respond(self, function: str, arguments: dict) -> str:
        started = time.perf_counter()
        try:
            api_result = self.call_backend_api(function, arguments)
        except BackendError as exc:
            self.last_timings["backend_ms"] = (time.perf_counter() - started) * 1000
            response = f"I couldn't complete that: {exc}. Could you double check the details?"
            self.reset()
            return response
        self.last_timings["backend_ms"] = (time.perf_counter() - started) * 1000
        template = SUCCESS_TEMPLATES.get(function, "Done.")
        response = template.format(**{**api_result, **arguments})
        self.reset()
        return response

    def call_backend_api(self, function: str, arguments: dict) -> dict:
        """Route a resolved function call to the real BankCo backend."""
        if function == "check_balance":
            return self.backend.check_balance(arguments["account_type"])
        if function == "get_statement":
            return self.backend.get_statement(arguments["account_type"], arguments.get("period"))
        if function == "transfer_money":
            return self.backend.transfer_money(
                arguments["amount"], arguments["from_account"], arguments["to_account"]
            )
        if function == "send_to_beneficiary":
            return self.backend.send_to_beneficiary(
                arguments["amount"], arguments["from_account"], arguments["beneficiary_name"]
            )
        if function == "add_beneficiary":
            result = self.backend.add_beneficiary(arguments["email"], arguments.get("nickname"))
            return {"display_name": result.get("nickname") or result.get("email")}
        if function == "list_beneficiaries":
            beneficiaries = self.backend.list_beneficiaries()
            if not beneficiaries:
                return {"beneficiary_summary": "You don't have any beneficiaries on file"}
            names = [item.get("nickname") or item.get("email") for item in beneficiaries]
            return {"beneficiary_summary": "Your beneficiaries are: " + ", ".join(names)}
        if function == "pay_bill":
            return self.backend.pay_bill(
                arguments["payee"], arguments["amount"], arguments.get("from_account")
            )
        if function == "cancel_card":
            return self.backend.cancel_card(
                arguments["card_type"], arguments["card_last_four"], arguments.get("reason")
            )
        if function == "replace_card":
            return self.backend.replace_card(arguments["card_type"], arguments["card_last_four"])
        if function == "activate_card":
            return self.backend.activate_card(arguments["card_last_four"])
        if function == "reset_pin":
            return self.backend.reset_pin(arguments["card_type"], arguments["card_last_four"])
        if function == "report_fraud":
            return self.backend.report_fraud(
                arguments["card_type"],
                arguments.get("card_last_four"),
                arguments.get("transaction_amount"),
            )
        # speak_to_human / greeting / goodbye / thank_you / intent_unclear: no backend call
        return {}


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------
def main() -> None:
    parser = argparse.ArgumentParser(description="BankCo text assistant (Stage 1)")
    parser.add_argument(
        "--model", type=str, default="model", help="Model name served by the backend"
    )
    parser.add_argument(
        "--port", type=int, default=8000, help="Port of the OpenAI-compatible server"
    )
    parser.add_argument(
        "--api-key", type=str, default="EMPTY", help="API key (default EMPTY)"
    )
    parser.add_argument(
        "--base-url", type=str, default=None, help="Base URL for remote deployment (overrides --port)"
    )
    parser.add_argument(
        "--debug", action="store_true", help="Print raw SLM output each turn"
    )
    parser.add_argument(
        "--backend-url", type=str, default="http://127.0.0.1:8001",
        help="Base URL of the BankCo FastAPI backend",
    )
    parser.add_argument(
        "--username", type=str, default="demo@bankco.io",
        help="Backend account to authenticate this session as",
    )
    parser.add_argument(
        "--password", type=str, default="demo1234", help="Password for --username"
    )
    args = parser.parse_args()

    base_url = args.base_url or f"http://127.0.0.1:{args.port}/v1"
    slm = SLMClient(model_name=args.model, api_key=args.api_key, base_url=base_url)
    backend = BankingAPIClient(
        base_url=args.backend_url, username=args.username, password=args.password
    )
    orchestrator = TextOrchestrator(slm, backend, debug=args.debug)

    print("BankCo Assistant (type 'quit' or 'exit' to stop)\n")
    try:
        while True:
            user_input = input("You: ").strip()
            if not user_input:
                continue
            response = orchestrator.process_utterance(user_input)
            if response is None:
                print("Bot: Goodbye! Thanks for calling BankCo.")
                break
            print(f"Bot: {response}")
    except (KeyboardInterrupt, EOFError):
        print("\nBot: Goodbye! Thanks for calling BankCo.")


if __name__ == "__main__":
    main()
