import os
import hashlib
import datetime
import jwt
from dotenv import load_dotenv

load_dotenv()

SECRET = os.getenv("JWT_SECRET", "dev-secret")


def hash_password(password):
    # make a secure one way hash with a random salt. Never store the real password.
    salt = os.urandom(16)
    dk = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, 200000)
    return salt.hex() + ":" + dk.hex()


def check_password(password, stored):
    # re-hash the typed password with the SAME salt and compare
    salt_hex, dk_hex = stored.split(":")
    salt = bytes.fromhex(salt_hex)
    dk = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, 200000)
    return dk.hex() == dk_hex


def make_token(username):
    # a signed token proving who is logged in, valid for 1 day
    payload = {
        "sub": username,
        "exp": datetime.datetime.utcnow() + datetime.timedelta(days=1),
    }
    return jwt.encode(payload, SECRET, algorithm="HS256")


def read_token(token):
    # verify a token and return the username inside, or None if bad/expired
    try:
        payload = jwt.decode(token, SECRET, algorithms=["HS256"])
        return payload["sub"]
    except Exception:
        return None