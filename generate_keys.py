#!/usr/bin/env python3
"""
generate_keys.py - RSA Host Key Generator for SSH Honeypot

This script generates the RSA host key required by Paramiko to run the SSH server.
Run this once before starting the honeypot for the first time.
"""

import os
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from cryptography.hazmat.backends import default_backend


def generate_rsa_key(key_path: str = "host_key.pem", key_size: int = 2048) -> None:
    """
    Generate an RSA private key and save it to a PEM file.
    
    Args:
        key_path: Path where the key will be saved
        key_size: Size of the RSA key in bits (default: 2048)
    """
    if os.path.exists(key_path):
        print(f"[!] Key file '{key_path}' already exists. Skipping generation.")
        print(f"[*] Delete it manually if you want to regenerate.")
        return
    
    print(f"[*] Generating {key_size}-bit RSA host key...")
    
    # Generate the RSA private key
    private_key = rsa.generate_private_key(
        public_exponent=65537,
        key_size=key_size,
        backend=default_backend()
    )
    
    # Serialize the private key to PEM format
    pem_data = private_key.private_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PrivateFormat.TraditionalOpenSSL,
        encryption_algorithm=serialization.NoEncryption()
    )
    
    # Write to file
    with open(key_path, "wb") as key_file:
        key_file.write(pem_data)
    
    # Set restrictive permissions (important for SSH keys)
    os.chmod(key_path, 0o600)
    
    print(f"[+] Host key successfully generated: {key_path}")
    print(f"[*] You can now start the honeypot with: python main.py")


if __name__ == "__main__":
    generate_rsa_key()
