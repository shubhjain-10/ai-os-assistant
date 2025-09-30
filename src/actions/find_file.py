import os
from typing import List

SEARCH_ROOTS = [
    "C:/Users/harsh/Documents",
    "C:/Users/harsh/Desktop"
]

def run(query: str) -> str:
    """Search for files containing query in SEARCH_ROOTS."""
    results = []
    try:
        for root in SEARCH_ROOTS:
            for dirpath, _, filenames in os.walk(root):
                for file in filenames:
                    if query.lower() in file.lower():
                        results.append(os.path.join(dirpath, file))
                        if len(results) >= 5:
                            break
            if len(results) >= 5:
                break

        if not results:
            return f"🔍 No files found for '{query}'."

        return "🔍 Found files:\n" + "\n".join(results)

    except Exception as e:
        return f"⚠️ File search error: {e}"
