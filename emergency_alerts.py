"""
emergency_alerts.py  —  Sends real Email alert to family when crash detected.
Uses Gmail SMTP (completely FREE, no API key, works in India perfectly).

HOW TO ACTIVATE (3 minutes):
──────────────────────────────
1. Go to your Gmail account → myaccount.google.com
2. Click "Security" → Turn ON "2-Step Verification" (if not already on)
3. Go back to Security → Search "App Passwords" → Click it
4. Select App: "Mail", Device: "Windows Computer" → Click "Generate"
5. Copy the 16-character password (e.g. abcd efgh ijkl mnop)
6. Paste it in .env as GMAIL_APP_PASSWORD (no spaces)

That's it! No paid accounts, no carrier issues, works worldwide.
"""

import os, time, smtplib
from datetime import datetime
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from dotenv import load_dotenv

load_dotenv()

# ── Gmail credentials from .env ─────────────────────────────────────
GMAIL_SENDER   = os.getenv("GMAIL_SENDER",       "")   # your Gmail address
GMAIL_PASSWORD = os.getenv("GMAIL_APP_PASSWORD",  "")   # 16-char App Password
FAMILY_EMAIL   = os.getenv("FAMILY_EMAIL",        "")   # family member's email
FAMILY_PHONE   = os.getenv("FAMILY_PHONE",        "")   # kept for reference

# ── Rate-limit guard ────────────────────────────────────────────────
_alert_sent      = False
_last_alert_time = 0.0


def send_family_sms(family_phone: str, family_name: str, lat: float, lng: float) -> dict:
    """
    Sends emergency email to family member with Google Maps link.
    (Function name kept as send_family_sms for compatibility with api_server.py)
    """
    global _alert_sent, _last_alert_time

    if _alert_sent and (time.time() - _last_alert_time) < 60:
        print("[ALERT] Already sent recently - skipping duplicate.", flush=True)
        return {"success": False, "reason": "rate_limited"}

    _alert_sent      = True
    _last_alert_time = time.time()

    timestamp = datetime.now().strftime("%d %b %Y, %I:%M %p")
    maps_link = f"https://maps.google.com/?q={lat},{lng}" if (lat and lng) else "Location unavailable"

    # ── Check credentials ───────────────────────────────────────────
    if not all([GMAIL_SENDER, GMAIL_PASSWORD, FAMILY_EMAIL]):
        print("\n[ALERT] Gmail not configured yet. Fill in .env to enable alerts.", flush=True)
        print(f"[ALERT] Would email: {FAMILY_EMAIL or 'NOT SET'}", flush=True)
        print(f"[ALERT] Location: {maps_link}", flush=True)
        return {"success": False, "reason": "gmail_not_configured"}

    # ── Build email ─────────────────────────────────────────────────
    subject = f"EMERGENCY: AI Driver Alert - Possible Accident Detected!"

    html_body = f"""
    <html><body style="font-family:Arial,sans-serif;background:#fff;padding:20px">
      <div style="max-width:500px;margin:auto;border:3px solid #dc2626;border-radius:12px;overflow:hidden">
        <div style="background:#dc2626;padding:20px;text-align:center">
          <h1 style="color:white;margin:0;font-size:24px">EMERGENCY ALERT</h1>
          <p style="color:#fca5a5;margin:5px 0 0">AI Driver Monitoring System</p>
        </div>
        <div style="padding:24px">
          <p style="font-size:16px;color:#1f2937">
            Hi <strong>{family_name}</strong>, the driver monitored by the AI system may have been involved in an <strong>accident</strong>.
          </p>

          <div style="background:#fef2f2;border:1px solid #fca5a5;border-radius:8px;padding:16px;margin:16px 0">
            <p style="margin:0;color:#7f1d1d;font-size:14px">
              <strong>Time of Detection:</strong> {timestamp}
            </p>
          </div>

          <a href="{maps_link}" style="display:block;background:#2563eb;color:white;text-align:center;padding:14px;border-radius:8px;text-decoration:none;font-size:16px;font-weight:bold;margin:16px 0">
            View Location on Google Maps
          </a>

          <p style="color:#6b7280;font-size:13px;text-align:center;margin-top:20px">
            Please call the driver immediately or dial <strong>112</strong> for emergency services.
          </p>
        </div>
      </div>
    </body></html>
    """

    # ── Send via Gmail SMTP ─────────────────────────────────────────
    try:
        msg = MIMEMultipart("alternative")
        msg["Subject"] = subject
        msg["From"]    = GMAIL_SENDER
        msg["To"]      = FAMILY_EMAIL
        msg.attach(MIMEText(html_body, "html"))

        with smtplib.SMTP_SSL("smtp.gmail.com", 465) as server:
            server.login(GMAIL_SENDER, GMAIL_PASSWORD)
            server.sendmail(GMAIL_SENDER, FAMILY_EMAIL, msg.as_string())

        print(f"[ALERT] Email sent to {family_name} ({FAMILY_EMAIL})", flush=True)
        return {"success": True, "method": "email", "to": FAMILY_EMAIL}

    except Exception as e:
        print(f"[ALERT] Email failed: {e}", flush=True)
        return {"success": False, "error": str(e)}


def reset_alert_state():
    global _alert_sent
    _alert_sent = False
    print("[ALERT] Alert state reset - ready for next event.", flush=True)
