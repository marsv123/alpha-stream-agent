import os

print("--- Starting File Verification Script ---")

# --- Verification 1: The .env file ---
print("\n" + "="*10 + " CONTENTS of .env FILE " + "="*10)
try:
    with open('.env', 'r', encoding='utf-8') as f:
        print(f.read())
except FileNotFoundError:
    print("!!! .env file NOT FOUND in this directory !!!")
print("="*41)


# --- Verification 2: The telegram_collector.py file ---
print("\n" + "="*5 + " CONTENTS of collectors/telegram_collector.py " + "="*5)
try:
    collector_path = os.path.join('collectors', 'telegram_collector.py')
    with open(collector_path, 'r', encoding='utf-8') as f:
        print(f.read())
except FileNotFoundError:
    print("!!! collectors/telegram_collector.py file NOT FOUND !!!")
print("="*61)

print("\n--- Verification Complete ---")