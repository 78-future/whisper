import asyncio
import os
import sys

from app.core.email_config import send_verification_email


async def main() -> int:
    recipient = os.getenv("SMTP_TEST_TO")
    if not recipient:
        print("SMTP_TEST_TO is required.")
        return 2

    username = os.getenv("SMTP_TEST_USERNAME", "Whisper Tester")
    code = os.getenv("SMTP_TEST_CODE", "123456")
    await send_verification_email(recipient, code, username)
    print(f"SMTP verification email sent to {recipient}.")
    return 0


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
