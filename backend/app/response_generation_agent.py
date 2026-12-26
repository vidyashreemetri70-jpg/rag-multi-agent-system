
import os
import httpx


GROQ_API_URL = "https://api.groq.com/openai/v1/chat/completions"


def generate_response(query, retrieved_results):

    if not retrieved_results:
        return (
            f"{query}\n"
            "- Information not found in the knowledge base."
        )

    context = "\n".join(
        str(item) for item in retrieved_results
    )

    prompt = f"""
You are a document-based AI knowledge assistant.

CURRENT USER QUESTION:
{query}

RETRIEVED INFORMATION:
{context}

IMPORTANT RULES:

1. Answer only the current user question.
2. Use ONLY the retrieved information.
3. Do not use outside knowledge.
4. Do not guess or invent information.
5. If the information is insufficient, write:
   Information not found in the knowledge base.
6. Keep the answer simple and direct.
7. Do not include an introduction or conclusion.
8. Do not create additional questions.
9. Do not include conversation history.

Return exactly this format:

{query}
- <answer>

Do not return anything else.
"""

    api_key = os.getenv("GROQ_API_KEY")

    if not api_key:
        raise ValueError("GROQ_API_KEY is not configured.")

    response = httpx.post(
        GROQ_API_URL,
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json"
        },
        json={
            "model": os.getenv(
                "GROQ_MODEL",
                "llama-3.3-70b-versatile"
            ),
            "messages": [
                {
                    "role": "user",
                    "content": prompt
                }
            ],
            "temperature": 0
        },
        timeout=90.0
    )

    response.raise_for_status()

    result = response.json()

    return (
        result["choices"][0]["message"]["content"].strip()
    )
