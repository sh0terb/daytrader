#!/usr/bin/env python3
import os
import sys
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

# Check if environment variables are set
key_id = os.getenv('APCA_API_KEY_ID')
secret_key = os.getenv('APCA_API_SECRET_KEY')

print("=== Environment Variable Check ===")
print(f"APCA_API_KEY_ID is set: {key_id is not None}")
print(f"APCA_API_SECRET_KEY is set: {secret_key is not None}")

if key_id:
    print(f"Key ID length: {len(key_id)}")
    print(f"Key ID starts with: {key_id[:10]}")
    print(f"Key ID ends with: {key_id[-10:]}")
    print(f"Key ID has whitespace: {key_id != key_id.strip()}")
else:
    print("Key ID is None or empty")

if secret_key:
    print(f"Secret Key length: {len(secret_key)}")
    print(f"Secret Key starts with: {secret_key[:10]}")
    print(f"Secret Key ends with: {secret_key[-10:]}")
    print(f"Secret Key has whitespace: {secret_key != secret_key.strip()}")
else:
    print("Secret Key is None or empty")

# Test API call
print("\n=== Testing API Call ===")
try:
    import requests
    headers = {
        'APCA-API-KEY-ID': key_id,
        'APCA-API-SECRET-KEY': secret_key
    }
    response = requests.get('https://paper-api.alpaca.markets/v2/account', headers=headers)
    print(f"Status Code: {response.status_code}")
    print(f"Response: {response.text[:200]}")
except Exception as e:
    print(f"Error: {e}")