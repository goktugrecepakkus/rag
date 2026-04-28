"""
Security module: RBAC, PIN authentication, audit logging, file encryption/decryption.
"""
import os
import hashlib
from datetime import datetime
from cryptography.fernet import Fernet

from config import (
    LOG_DIR, PIN_HASH, ENCRYPTION_KEY,
    SENSITIVE_TOOLS, ADMIN_TOOLS, ANALYST_TOOLS,
    print_success, print_error, print_security, print_warning,
)

# ─── Global Security State ────────────────────────────────────────
CURRENT_ROLE = 'viewer'
IS_AUTHENTICATED = False
TELEGRAM_MODE = False  # When True, skip interactive PIN (chat_id is the auth)


def set_role(role: str):
    global CURRENT_ROLE
    CURRENT_ROLE = role


def get_role() -> str:
    return CURRENT_ROLE


def reset_auth():
    global IS_AUTHENTICATED
    IS_AUTHENTICATED = False


def set_telegram_mode(enabled: bool):
    global TELEGRAM_MODE, IS_AUTHENTICATED
    TELEGRAM_MODE = enabled
    if enabled:
        IS_AUTHENTICATED = True  # pre-auth: Telegram chat_id is the gate


# ─── Audit Logging ────────────────────────────────────────────────

def audit_log(action: str, status: str, reason: str = ""):
    """Append an entry to the audit trail."""
    log_file = os.path.join(LOG_DIR, "audit.log")
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    entry = f"[{timestamp}] USER={CURRENT_ROLE} ACTION={action} STATUS={status} {reason}\n"
    with open(log_file, "a", encoding="utf-8") as f:
        f.write(entry)


def read_audit_log() -> str:
    """Return the contents of the audit log."""
    log_file = os.path.join(LOG_DIR, "audit.log")
    if not os.path.exists(log_file):
        return "Audit log is empty."
    with open(log_file, "r", encoding="utf-8") as f:
        return f.read()


# ─── PIN Authentication ───────────────────────────────────────────

def verify_pin(pin: str) -> bool:
    """Check a PIN against the stored hash."""
    return hashlib.sha256(pin.encode()).hexdigest() == PIN_HASH


def check_rbac_and_auth(tool_name: str) -> str | None:
    """
    Enforce RBAC and PIN authentication before sensitive tool execution.
    Returns an error message string if denied, or None if OK.
    """
    global IS_AUTHENTICATED

    # Role check
    if tool_name in ADMIN_TOOLS and CURRENT_ROLE != 'admin':
        audit_log(tool_name, "denied", "insufficient_role")
        return "Yetkiniz bu işlemi gerçekleştirmek için yeterli değil. Gerekli rol: admin."

    if tool_name in ANALYST_TOOLS and CURRENT_ROLE not in ['analyst', 'admin']:
        audit_log(tool_name, "denied", "insufficient_role")
        return "Yetkiniz bu işlemi gerçekleştirmek için yeterli değil. Gerekli rol: analyst veya admin."

    # PIN check for sensitive tools
    if tool_name in SENSITIVE_TOOLS and not IS_AUTHENTICATED:
        if TELEGRAM_MODE:
            # Telegram chat_id whitelist already authenticates the user
            IS_AUTHENTICATED = True
            audit_log(tool_name, "auth_success", "telegram_mode")
        else:
            print_security(f"'{tool_name}' aracı hassas veri veya sistem komutu içeriyor.")
            pin = input(f"  [PIN] Devam etmek icin PIN girin: ")
            if verify_pin(pin):
                IS_AUTHENTICATED = True
                print_success("Yetkilendirme başarılı.")
                audit_log(tool_name, "auth_success")
            else:
                audit_log(tool_name, "denied", "invalid_pin")
                return "Hata: Geçersiz PIN. İşlem reddedildi."

    return None  # OK


# ─── File Encryption ──────────────────────────────────────────────

def encrypt_report(content: str, output_path: str) -> str:
    """Encrypt content and save to file."""
    try:
        if not ENCRYPTION_KEY:
            return "Error: ENCRYPTION_KEY is not set in .env"
        f = Fernet(ENCRYPTION_KEY.encode('utf-8'))
        encrypted_data = f.encrypt(content.encode('utf-8'))
        with open(output_path, 'wb') as file:
            file.write(encrypted_data)
        audit_log("encrypt_report", "success", f"output={output_path}")
        return f"Report successfully encrypted and saved to {output_path}"
    except Exception as e:
        return f"Error encrypting report: {e}"


def decrypt_report(file_path: str) -> str:
    """Read and decrypt an encrypted file."""
    try:
        if not ENCRYPTION_KEY:
            return "Error: ENCRYPTION_KEY is not set in .env"
        if not os.path.exists(file_path):
            return f"Error: File '{file_path}' not found."
        f = Fernet(ENCRYPTION_KEY.encode('utf-8'))
        with open(file_path, 'rb') as file:
            encrypted_data = file.read()
        decrypted_data = f.decrypt(encrypted_data).decode('utf-8')
        audit_log("decrypt_report", "success", f"file={file_path}")
        return f"Decrypted Content:\n{decrypted_data[:1000]}"
    except Exception as e:
        return f"Error decrypting report: {e}"
