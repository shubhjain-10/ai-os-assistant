import os
from typing import List

# SEARCH_ROOTS = [
#     "C:/Users/harsh/Documents",
#     "C:/Users/harsh/Desktop"
# ]

# def find_file(query: str) -> str:
#     """Search for files containing query in SEARCH_ROOTS."""
#     results = []
#     try:
#         for root in SEARCH_ROOTS:
#             for dirpath, _, filenames in os.walk(root):
#                 for file in filenames:
#                     if query.lower() in file.lower():
#                         results.append(os.path.join(dirpath, file))
#                         if len(results) >= 5:
#                             break
#             if len(results) >= 5:
#                 break

#         if not results:
#             return f"🔍 No files found for '{query}'."

#         return "🔍 Found files:\n" + "\n".join(results)

#     except Exception as e:
#         return f"⚠️ File search error: {e}"


# Add more search locations if needed
SEARCH_ROOTS = [
    "C:/Users/harsh/Documents",
    "C:/Users/harsh/Desktop"
]

def find_file(query: str) -> str:
    """Search for files containing query in SEARCH_ROOTS."""
    results = []
    try:
        query_lower = query.lower()
        for root in SEARCH_ROOTS:
            for dirpath, _, filenames in os.walk(root):
                for file in filenames:
                    if query_lower in file.lower():
                        results.append(os.path.join(dirpath, file))
                        if len(results) >= 5:  # limit results
                            break
                if len(results) >= 5:
                    break
            if len(results) >= 5:
                break

        if not results:
            return f"🔍 No files found for '{query}'."

        return "🔍 Found files:\n" + "\n".join(results)

    except Exception as e:
        return f"⚠️ File search error: {e}"
