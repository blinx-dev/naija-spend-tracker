"""
NaijaSpend Tracker - WhatsApp Bot + Bank Alert Parser
Built for everyday Nigerians to track their spending via WhatsApp.
"""

from flask import Flask, request
from twilio.twiml.messaging_response import MessagingResponse
from database import log_expense, get_summary, get_weekly_summary
from parser import parse_bank_alert, parse_manual_entry

app = Flask(__name__)


@app.route("/", methods=["GET"])
def home():
    return "✅ NaijaSpend Tracker is running!", 200


@app.route("/webhook", methods=["POST"])
def webhook():
    """Receives all WhatsApp messages from Twilio."""
    incoming_msg = request.values.get("Body", "").strip()
    sender = request.values.get("From", "")

    resp = MessagingResponse()
    msg = resp.message()

    # ---- STEP 1: Try to parse as a Bank Alert SMS ----
    expense = parse_bank_alert(incoming_msg)

    # ---- STEP 2: If not a bank alert, try manual entry ----
    if not expense:
        expense = parse_manual_entry(incoming_msg)

    # ---- STEP 3: Log it or handle commands ----
    if expense:
        log_expense(
            phone=sender,
            amount=expense["amount"],
            category=expense["category"],
            description=expense["description"],
            source=expense["source"]
        )
        reply = (
            f"✅ *Logged!*\n"
            f"₦{expense['amount']:,.0f} → {expense['category'].title()}\n"
            f"_{expense['description']}_\n\n"
            f"Send *summary* to see today's spending 📊"
        )
        msg.body(reply)

    elif incoming_msg.lower() in ["summary", "today", "report"]:
        msg.body(get_summary(sender, "today"))

    elif incoming_msg.lower() in ["week", "weekly", "this week"]:
        msg.body(get_weekly_summary(sender))

    elif incoming_msg.lower() == "help":
        msg.body(
            "🤖 *NaijaSpend Tracker*\n\n"
            "━━━ Log Spending ━━━\n"
            "Just type what you spent:\n"
            "• _500 food_\n"
            "• _spent 1200 transport_\n"
            "• _recharge 200_\n"
            "• _danfo 150_\n\n"
            "Or *forward your bank debit SMS* directly and I'll extract it automatically! 🏦\n\n"
            "━━━ Check Reports ━━━\n"
            "• *summary* – Today's spending\n"
            "• *week* – This week's spending\n"
            "• *help* – Show this menu"
        )

    else:
        msg.body(
            "🤔 I didn't catch that.\n\n"
            "Try: _500 food_ or _1200 transport_\n"
            "Or forward your bank debit SMS directly!\n\n"
            "Send *help* to see all options."
        )

    return str(resp)


if __name__ == "__main__":
    app.run(debug=True, port=5000)
