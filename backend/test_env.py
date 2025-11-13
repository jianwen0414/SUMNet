"""
Environment variables test script
Verifies all required credentials are set
"""

import os
from dotenv import load_dotenv

# Load .env file
load_dotenv()

print("=" * 60)
print("Environment Variables Check")
print("=" * 60)

required_vars = [
    'HANA_HOST',
    'HANA_USER',
    'HANA_PASS',
    'BPA_WORKFLOW_URL',
    'BPA_AUTH_TOKEN',
    'DEFAULT_TECHNICIAN'
]

optional_vars = [
    'LEAK_MODEL_URL',
    'IMAGE_MODEL_URL'
]

print("\n✓ Required Variables:")
all_set = True
for var in required_vars:
    value = os.getenv(var)
    if value:
        # Mask sensitive values
        if 'PASS' in var or 'TOKEN' in var:
            display = f"{value[:4]}...{value[-4:]}" if len(value) > 8 else "***"
        else:
            display = value
        print(f"  {var}: {display}")
    else:
        print(f"  ❌ {var}: NOT SET")
        all_set = False

print("\n⚠ Optional Variables:")
for var in optional_vars:
    value = os.getenv(var)
    print(f"  {var}: {value if value else 'Not set (will use fallback)'}")

print("\n" + "=" * 60)
if all_set:
    print("✅ All required variables are set!")
else:
    print("❌ Some required variables are missing!")
print("=" * 60)
