import base64

from common.signing import PRIVATE_KEY_FILE, PUBLIC_KEY_FILE
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey


def main():
    if PRIVATE_KEY_FILE.exists():
        key = Ed25519PrivateKey.from_private_bytes(PRIVATE_KEY_FILE.read_bytes())
    else:
        key = Ed25519PrivateKey.generate()
        PRIVATE_KEY_FILE.write_bytes(key.private_bytes_raw())
        PRIVATE_KEY_FILE.chmod(0o444)
    public = key.public_key().public_bytes_raw()
    PUBLIC_KEY_FILE.unlink(missing_ok=True)
    PUBLIC_KEY_FILE.write_text(base64.b64encode(public).decode())


if __name__ == "__main__":
    main()
