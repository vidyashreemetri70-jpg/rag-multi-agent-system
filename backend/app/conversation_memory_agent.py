
from collections import deque

# Keep the latest 20 conversation turns per session.
MAX_MEMORY_TURNS = 20

conversation_history = {}


def add_memory(query, answer, session_id="default"):
    if session_id not in conversation_history:
        conversation_history[session_id] = deque(
            maxlen=MAX_MEMORY_TURNS
        )

    conversation_history[session_id].append({
        "query": query,
        "answer": answer
    })


def get_memory(session_id="default"):
    history = conversation_history.get(session_id, ())
    return list(history)


def get_recent_memory(limit=3, session_id="default"):
    if limit <= 0:
        return []

    history = conversation_history.get(session_id, ())
    return list(history)[-limit:]


def get_last_memory(session_id="default"):
    history = conversation_history.get(session_id)

    if not history:
        return None

    return history[-1]


def clear_memory(session_id="default"):
    conversation_history.pop(session_id, None)
