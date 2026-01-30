import os

# List of possible database names your app might be using
files_to_check = [
    'database.db', 
    'nutritrack_gov.db', 
    'site.db',
    'instance/database.db', 
    'instance/nutritrack_gov.db'
]

print("--- CLEANING OLD DATABASE FILES ---")
found = False
for filename in files_to_check:
    if os.path.exists(filename):
        try:
            os.remove(filename)
            print(f"✅ DELETED old file: {filename}")
            found = True
        except Exception as e:
            print(f"❌ Could not delete {filename}. Error: {e}")
            print("👉 Try closing VS Code and reopening it, then run this again.")

if not found:
    print("ℹ️  No old database files found. You are clean!")
else:
    print("\n🎉 SUCCESS! Old databases removed.")
    print("👉 Now run: python app.py")