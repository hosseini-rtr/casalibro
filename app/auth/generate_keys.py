#!/usr/bin/env python
"""
Generate RSA key pair for JWT signing (RS256).
Run this script to generate keys for production use.
"""
import argparse
from pathlib import Path
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import rsa


def generate_keys(key_size: int = 2048) -> tuple[bytes, bytes]:
    """Generate RSA private and public key pair."""
    private_key = rsa.generate_private_key(
        public_exponent=65537,
        key_size=key_size,
    )

    private_pem = private_key.private_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PrivateFormat.PKCS8,
        encryption_algorithm=serialization.NoEncryption(),
    )

    public_key = private_key.public_key()
    public_pem = public_key.public_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PublicFormat.SubjectPublicKeyInfo,
    )

    return private_pem, public_pem


def main():
    parser = argparse.ArgumentParser(description="Generate RSA keys for JWT signing")
    parser.add_argument("--key-size", type=int, default=2048, help="RSA key size (default: 2048)")
    parser.add_argument("--output-dir", type=str, default=".", help="Output directory for keys")
    parser.add_argument("--print-env", action="store_true", help="Print environment variable format")
    args = parser.parse_args()

    private_pem, public_pem = generate_keys(args.key_size)

    output_dir = Path(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    private_key_path = output_dir / "jwt_private_key.pem"
    public_key_path = output_dir / "jwt_public_key.pem"

    private_key_path.write_bytes(private_pem)
    public_key_path.write_bytes(public_pem)

    # Set restrictive permissions on private key
    private_key_path.chmod(0o600)

    print(f"Private key saved to: {private_key_path}")
    print(f"Public key saved to: {public_key_path}")

    if args.print_env:
        print("\n--- Environment Variables ---")
        print(f"JWT_PRIVATE_KEY=\"{private_pem.decode().replace(chr(10), '\\n')}\"")
        print(f"JWT_PUBLIC_KEY=\"{public_pem.decode().replace(chr(10), '\\n')}\"")
        print("JWT_ALGORITHM=RS256")


if __name__ == "__main__":
    main()