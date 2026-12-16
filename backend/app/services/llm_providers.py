"""Local and Cloud AI provider clients plus offline RAG synthesis."""

import re
from dataclasses import dataclass
from typing import Any, Dict, List, Optional

import httpx

from ..config import Settings
from ..schemas import ProposedAction, RetrievedMemorySnippet


@dataclass
class ProviderReply:
    text: str
    model_used: str
    provider_used: str
    prompt_tokens: int
    completion_tokens: int
    offline_fallback: bool = False


def estimate_tokens(text: str) -> int:
    return max(1, len(text.split()) * 4 // 3)


def extract_proposed_actions(user_message: str) -> List[ProposedAction]:
    """Identify explicit user-requested Android automation actions."""
    msg = user_message.strip()
    lower = msg.lower()
    actions: List[ProposedAction] = []

    open_match = re.search(r"\bopen\s+([a-zA-Z0-9 ._-]{2,32})", lower)
    if open_match:
        app_name = open_match.group(1).strip(" .!?")
        if "setting" in app_name:
            actions.append(
                ProposedAction(
                    action_type="open_settings",
                    label=f"Open Android Settings ({app_name})",
                    target=app_name,
                    params={"section": app_name},
                    risk_level="medium",
                    requires_confirmation=True,
                )
            )
        else:
            actions.append(
                ProposedAction(
                    action_type="open_app",
                    label=f"Open {app_name.title()}",
                    target=app_name,
                    params={"app_name": app_name},
                    risk_level="low",
                    requires_confirmation=True,
                )
            )

    url_match = re.search(r"(https?://[^\s]+)", msg)
    if url_match or re.search(r"\b(launch|visit|browse|go to)\s+([a-z0-9.-]+\.[a-z]{2,})", lower):
        url = url_match.group(1) if url_match else f"https://{re.search(r'([a-z0-9.-]+\\.[a-z]{2,})', lower).group(1)}"
        actions.append(
            ProposedAction(
                action_type="launch_website",
                label=f"Launch {url}",
                target=url,
                params={"url": url},
                risk_level="low",
                requires_confirmation=True,
            )
        )

    remind_match = re.search(r"\bremind(?:\s+me)?\s+(?:to\s+)?(.+)", msg, re.IGNORECASE)
    if remind_match:
        task_text = remind_match.group(1).strip(" .!?")
        actions.append(
            ProposedAction(
                action_type="create_reminder",
                label=f"Create Reminder: {task_text[:48]}",
                target=task_text,
                params={"title": task_text, "delay_minutes": 30},
                risk_level="low",
                requires_confirmation=True,
            )
        )

    if any(kw in lower for kw in ("send message", "text ", "sms ", "whatsapp ", "email ")):
        actions.append(
            ProposedAction(
                action_type="draft_message",
                label="Draft Message in Messaging App",
                target="messaging_intent",
                params={"body": msg},
                risk_level="sensitive",
                requires_confirmation=True,
            )
        )

    return actions


def build_rag_system_prompt(
    memories: List[RetrievedMemorySnippet],
    knowledge_links: List[str],
    device_context: Dict[str, Any],
) -> str:
    parts = [
        "You are NovaDroid, a privacy-first, context-aware Android AI operating companion.",
        "Always respect user consent, cite saved memories accurately when relevant, and never claim to execute system actions without explicit confirmation.",
    ]
    if memories:
        parts.append("\nRelevant Personal Memories:")
        for mem in memories:
            parts.append(f"- [{mem.layer}/{mem.category}] {mem.title}: {mem.summary} (relevance={mem.score:.2f})")
    if knowledge_links:
        parts.append("\nKnowledge Graph Connections:")
        for link in knowledge_links:
            parts.append(f"- {link}")
    if device_context:
        parts.append(f"\nAuthorized Device Context: {device_context}")
    return "\n".join(parts)


async def call_openai_compatible(
    api_key: str,
    base_url: str,
    model: str,
    system_prompt: str,
    history: List[Dict[str, str]],
    user_message: str,
) -> ProviderReply:
    messages = [{"role": "system", "content": system_prompt}, *history, {"role": "user", "content": user_message}]
    async with httpx.AsyncClient(timeout=30.0) as client:
        resp = await client.post(
            f"{base_url.rstrip('/')}/chat/completions",
            headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
            json={"model": model, "messages": messages, "temperature": 0.4},
        )
        resp.raise_for_status()
        data = resp.json()
    content = data["choices"][0]["message"]["content"]
    usage = data.get("usage", {})
    return ProviderReply(
        text=content,
        model_used=model,
        provider_used="openai",
        prompt_tokens=usage.get("prompt_tokens", estimate_tokens(system_prompt + user_message)),
        completion_tokens=usage.get("completion_tokens", estimate_tokens(content)),
    )


async def call_anthropic(
    api_key: str,
    model: str,
    system_prompt: str,
    history: List[Dict[str, str]],
    user_message: str,
) -> ProviderReply:
    messages = [*history, {"role": "user", "content": user_message}]
    async with httpx.AsyncClient(timeout=30.0) as client:
        resp = await client.post(
            "https://api.anthropic.com/v1/messages",
            headers={
                "x-api-key": api_key,
                "anthropic-version": "2023-06-01",
                "content-type": "application/json",
            },
            json={"model": model, "max_tokens": 1024, "system": system_prompt, "messages": messages},
        )
        resp.raise_for_status()
        data = resp.json()
    content = "".join(block.get("text", "") for block in data.get("content", []) if block.get("type") == "text")
    usage = data.get("usage", {})
    return ProviderReply(
        text=content,
        model_used=model,
        provider_used="anthropic",
        prompt_tokens=usage.get("input_tokens", estimate_tokens(system_prompt + user_message)),
        completion_tokens=usage.get("output_tokens", estimate_tokens(content)),
    )


async def call_gemini(
    api_key: str,
    model: str,
    system_prompt: str,
    user_message: str,
) -> ProviderReply:
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={api_key}"
    payload = {
        "systemInstruction": {"parts": [{"text": system_prompt}]},
        "contents": [{"role": "user", "parts": [{"text": user_message}]}],
    }
    async with httpx.AsyncClient(timeout=30.0) as client:
        resp = await client.post(url, json=payload)
        resp.raise_for_status()
        data = resp.json()
    candidates = data.get("candidates", [])
    parts = candidates[0]["content"]["parts"] if candidates else []
    content = "".join(p.get("text", "") for p in parts)
    meta = data.get("usageMetadata", {})
    return ProviderReply(
        text=content,
        model_used=model,
        provider_used="gemini",
        prompt_tokens=meta.get("promptTokenCount", estimate_tokens(system_prompt + user_message)),
        completion_tokens=meta.get("candidatesTokenCount", estimate_tokens(content)),
    )


async def call_ollama_local(
    base_url: str,
    model: str,
    system_prompt: str,
    history: List[Dict[str, str]],
    user_message: str,
) -> Optional[ProviderReply]:
    messages = [{"role": "system", "content": system_prompt}, *history, {"role": "user", "content": user_message}]
    try:
        async with httpx.AsyncClient(timeout=8.0) as client:
            resp = await client.post(
                f"{base_url.rstrip('/')}/api/chat",
                json={"model": model, "messages": messages, "stream": False},
            )
            if resp.status_code != 200:
                return None
            data = resp.json()
            text = data.get("message", {}).get("content", "").strip()
            if not text:
                return None
            return ProviderReply(
                text=text,
                model_used=model,
                provider_used="ollama-local",
                prompt_tokens=data.get("prompt_eval_count", estimate_tokens(system_prompt + user_message)),
                completion_tokens=data.get("eval_count", estimate_tokens(text)),
            )
    except Exception:
        return None


def run_offline_nova_core(
    user_message: str,
    memories: List[RetrievedMemorySnippet],
    knowledge_links: List[str],
    proposed_actions: List[ProposedAction],
    reason: str,
) -> ProviderReply:
    """Deterministic on-device / offline synthesis grounded in retrieved memories and intents."""
    sections: List[str] = []
    lower = user_message.lower()

    if memories:
        top = memories[0]
        if any(q in lower for q in ("what", "who", "when", "where", "remember", "recall", "tell me about", "my ")):
            sections.append(f"Based on your saved memory **{top.title}**: {top.summary}")
        else:
            sections.append(f"I retrieved {len(memories)} relevant personal memory item(s), led by **{top.title}** ({top.summary}).")
        if len(memories) > 1:
            others = "; ".join(f"{m.title}: {m.summary}" for m in memories[1:3])
            sections.append(f"Additional context: {others}.")
    elif "summarize" in lower or "summary" in lower:
        body = re.sub(r"^.*?(summarize|summary)\s*:?\s*", "", user_message, flags=re.IGNORECASE).strip()
        sentences = [s.strip() for s in re.split(r"(?<=[.!?])\s+", body) if s.strip()]
        summary = " ".join(sentences[:3]) if sentences else body[:240]
        sections.append(f"**Offline Summary:** {summary}")
    else:
        sections.append(
            f"NovaCore Local processed your request offline: \"{user_message[:180]}\"."
        )

    if knowledge_links:
        sections.append("Knowledge graph links: " + " | ".join(knowledge_links[:3]))

    if proposed_actions:
        labels = ", ".join(a.label for a in proposed_actions)
        sections.append(f"Prepared Android action(s) awaiting your confirmation: {labels}.")

    if not memories and not proposed_actions:
        sections.append(
            "Tip: Save notes in Memory Center or configure a cloud/local GGUF/Ollama model in AI Model Manager for richer generative reasoning."
        )

    text = "\n\n".join(sections)
    return ProviderReply(
        text=text,
        model_used="nova-core-offline",
        provider_used="novadroid-local",
        prompt_tokens=estimate_tokens(user_message),
        completion_tokens=estimate_tokens(text),
        offline_fallback=True,
    )
