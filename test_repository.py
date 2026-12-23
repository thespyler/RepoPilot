
from backend.repository.scanner import scan_repository
from backend.repository.reader import read_file

REPO_PATH = "."

files = scan_repository(REPO_PATH)

print("\nDISCOVERED FILES:")

for file in files:
    print(file)

print("\nREADING MAIN.PY:")

content = read_file(REPO_PATH, "backend/main.py")

print(content)
