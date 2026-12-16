"""Generate a PBKDF2 password hash for JOBHUNT_ADMIN_PASSWORD_HASH."""
import getpass
import hashlib
import secrets


def main():
    password = getpass.getpass("Choose a strong dashboard password: ")
    confirm = getpass.getpass("Confirm password: ")
    if len(password) < 14:
        raise SystemExit("Use at least 14 characters.")
    if password != confirm:
        raise SystemExit("Passwords do not match.")
    rounds = 600_000
    salt = secrets.token_bytes(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, rounds)
    print(f"pbkdf2_sha256${rounds}${salt.hex()}${digest.hex()}")


if __name__ == "__main__":
    main()
