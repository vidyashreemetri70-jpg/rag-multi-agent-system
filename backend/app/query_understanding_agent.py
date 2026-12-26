
def classify_query(query):

    query = str(query).strip()
    query_lower = query.lower()

    if not query:
        return {
            "query": "",
            "query_type": "ambiguous",
            "confidence": 0.0
        }

    if "difference" in query_lower or "compare" in query_lower:
        query_type = "comparative"

    elif any(word in query_lower for word in [
        "how", "steps", "process", "procedure"
    ]):
        query_type = "procedural"

    elif "?" in query_lower or query_lower.startswith((
        "what", "who", "when", "where", "why", "which", "is", "are"
    )):
        query_type = "factual"

    else:
        query_type = "ambiguous"

    return {
        "query": query,
        "query_type": query_type,
        "confidence": 0.9 if query_type != "ambiguous" else 0.5
    }
