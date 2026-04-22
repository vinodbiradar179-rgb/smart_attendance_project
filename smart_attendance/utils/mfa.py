import os, random, smtplib, time
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText

OTP_EXPIRY_SECONDS = 300

def generate_otp():
    return str(random.SystemRandom().randint(100000, 999999))

def send_otp_email(to_email, otp, name):
    print(f"\n{'='*50}")
    print(f"  [OTP] for {name}: {otp}")
    print(f"{'='*50}\n")
    return True

def is_otp_valid(stored_otp, stored_time, entered_otp):
    if not stored_otp or not stored_time:
        return False
    if time.time() - stored_time > OTP_EXPIRY_SECONDS:
        return False
    return entered_otp.strip() == stored_otp