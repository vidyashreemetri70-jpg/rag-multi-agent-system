# ============================================================
# CONVERSATION MEMORY AGENT
# ============================================================


from collections import defaultdict, deque

# Separate conversation history by session
conversation_history = defaultdict(
    lambda: deque(maxlen=20)
)


def add_memory(query, answer, session_id="default"):

    conversation_history[session_id].append({
        "query": query,
        "answer": answer
    })


def get_memory(session_id="default"):

    return list(conversation_history[session_id])


def get_recent_memory(limit=3, session_id="default"):

    if limit <= 0:
        return []

    return list(conversation_history[session_id])[-limit:]


def get_last_memory(session_id="default"):

    history = conversation_history[session_id]

    if not history:
        return None

    return history[-1]


def clear_memory(session_id="default"):

    conversation_history.pop(session_id, None)


def add_memory(query, answer):

    conversation_history.append({
        "query": query,
        "answer": answer
    })


def get_memory():

    return conversation_history


def get_recent_memory(limit=3):

    return conversation_history[-limit:]


def get_last_memory():

    if not conversation_history:
        return None

    return conversation_history[-1]


def clear_memory():

    conversation_history.clear()
