"""
scheduler.py - Sends automatic weekly spending summaries to all users every Sunday.
Run this separately with: python scheduler.py
Or set it up as a cron job on your server.
"""

import schedule
import time
from twilio.rest import Client
from database import get_all_users, get_weekly_summary
import os

# ---- Fill in your Twilio credentials here ----
TWILIO_SID   = os.environ.get("TWILIO_SID", "YOUR_TWILIO_SID")
TWILIO_TOKEN = os.environ.get("TWILIO_TOKEN", "YOUR_TWILIO_TOKEN")
TWILIO_FROM  = os.environ.get("TWILIO_FROM", "whatsapp:+14155238886")  # Twilio sandbox number

client = Client(TWILIO_SID, TWILIO_TOKEN)


def send_weekly_reports():
    """Send a weekly summary to every user who has logged spending."""
    print(f"[Scheduler] Sending weekly reports...")
    users = get_all_users()
    sent = 0

    for phone in users:
        try:
            summary = get_weekly_summary(phone)
            message = (
                "🗓️ *Your Weekly NaijaSpend Report*\n\n"
                f"{summary}\n\n"
                "Keep tracking — knowledge is power! 💪"
            )
            client.messages.create(
                body=message,
                from_=TWILIO_FROM,
                to=phone
            )
            sent += 1
            print(f"  ✅ Sent to {phone}")
        except Exception as e:
            print(f"  ❌ Failed for {phone}: {e}")

    print(f"[Scheduler] Done. Sent {sent}/{len(users)} reports.")


# Schedule: every Sunday at 8:00 PM Nigeria time (WAT = UTC+1)
schedule.every().sunday.at("19:00").do(send_weekly_reports)  # 19:00 UTC = 20:00 WAT

print("✅ Scheduler started. Will send weekly reports every Sunday at 8 PM (Nigeria time).")
print("Press CTRL+C to stop.\n")

while True:
    schedule.run_pending()
    time.sleep(60)  # Check every minute
