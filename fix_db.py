import os

print("--- FIXING DATABASE ---")

# The database can be in two places. We delete both to be safe.
paths = ["database.db", "instance/database.db"]

for path in paths:
    if os.path.exists(path):
        try:
            os.remove(path)
            print(f"✅ DELETED OLD FILE: {path}")
        except Exception as e:
            print(f"❌ ERROR: Could not delete {path}. Close the app and try again.")
            print(f"Reason: {e}")
    else:
        print(f"Checked {path}... Clean.")

print("\n--- SUCCESS ---")
print("Now run 'python app.py' and the app will create a NEW, CORRECT database.")