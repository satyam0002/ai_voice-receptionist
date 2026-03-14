"""
Call Simulator

Interactive CLI tool that simulates a phone call by sending the same
HTTP requests that Fonoster would send to the webhook endpoint.

Usage:
    python -m telephony.call_simulator

This lets you test the entire telephony flow without Docker or Fonoster.
"""

import uuid
import httpx
import sys


# Server URL — change if running on a different host/port
SERVER_URL = "http://localhost:8000"
WEBHOOK_URL = f"{SERVER_URL}/telephony/webhook"


def print_header():
    """Print a nice header for the simulator."""
    print()
    print("=" * 55)
    print("  📞  CALL SIMULATOR — AI Voice Reservation Agent")
    print("=" * 55)
    print()
    print("  This simulates a phone call to the AI agent.")
    print("  Type what the 'caller' would say.")
    print("  Type 'hangup' or 'quit' to end the call.")
    print()
    print("-" * 55)


def send_webhook(event_type: str, call_sid: str, speech: str = "") -> dict:
    """
    Send a webhook request to the FastAPI server.

    Args:
        event_type: "new_call", "gather_result", or "hangup"
        call_sid: Unique call identifier
        speech: Caller's speech text (for gather_result only)

    Returns:
        dict: Server response
    """
    payload = {
        "type": event_type,
        "call_sid": call_sid
    }

    if speech:
        payload["speech"] = speech

    try:
        with httpx.Client(timeout=60.0) as client:
            response = client.post(WEBHOOK_URL, json=payload)
            response.raise_for_status()
            return response.json()
    except httpx.ConnectError:
        print("\n  ❌ Cannot connect to server at", SERVER_URL)
        print("  Make sure the server is running: python app.py")
        sys.exit(1)
    except httpx.HTTPStatusError as e:
        print(f"\n  ❌ Server error: {e.response.status_code}")
        print(f"  {e.response.text}")
        sys.exit(1)


def print_verbs(response: dict):
    """
    Print the voice verbs from the server response in a readable way.
    Shows what Fonoster would do with these verbs.
    """
    verbs = response.get("verbs", [])

    for verb in verbs:
        action = verb.get("verb", "")

        if action == "answer":
            print("\n  📱 [Call answered]")
        elif action == "say":
            text = verb.get("text", "")
            print(f"\n  🤖 Agent: {text}")
        elif action == "gather":
            pass  # We'll prompt the user to type
        elif action == "hangup":
            print("\n  📴 [Call ended by agent]")


def run_simulator():
    """Run the interactive call simulator."""
    print_header()

    # Generate a unique call ID
    call_sid = f"sim_{uuid.uuid4().hex[:8]}"
    print(f"  Call ID: {call_sid}")
    print()

    # Step 1: Start the call
    print("  📞 Dialing...")
    response = send_webhook("new_call", call_sid)
    print_verbs(response)

    # Step 2: Conversation loop
    while True:
        print()
        try:
            user_input = input("  🗣️  Caller: ").strip()
        except (KeyboardInterrupt, EOFError):
            print("\n")
            user_input = "hangup"

        if not user_input:
            continue

        # Check for exit commands
        if user_input.lower() in ("hangup", "quit", "exit", "q"):
            print("\n  📴 [Caller hung up]")
            send_webhook("hangup", call_sid)
            break

        # Send the speech to the webhook
        response = send_webhook("gather_result", call_sid, speech=user_input)
        print_verbs(response)

        # Check if reservation was saved (call complete)
        if response.get("reservation_saved"):
            print("\n  ✅ Reservation saved successfully!")
            break

        # Check if agent hung up
        verbs = response.get("verbs", [])
        if any(v.get("verb") == "hangup" for v in verbs):
            break

    # Done
    print()
    print("-" * 55)
    print(f"  Call {call_sid} completed.")
    print("  Check reservations: GET {SERVER_URL}/reservations")
    print("  Check call log:     call_logs/{call_sid}.txt")
    print("-" * 55)
    print()


if __name__ == "__main__":
    run_simulator()
