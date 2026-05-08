"""VDTS 大模型统一客户端 - OpenAI 兼容接口"""
from openai import AsyncOpenAI
from shared.config import settings
from shared.utils.logger import logger

_client: AsyncOpenAI | None = None


def get_llm_client() -> AsyncOpenAI:
    global _client
    if _client is None:
        _client = AsyncOpenAI(
            api_key=settings.LLM_API_KEY,
            base_url=settings.LLM_BASE_URL,
        )
    return _client


async def chat_completion(
    system_prompt: str,
    user_message: str,
    model: str | None = None,
    temperature: float = 0.3,
    max_tokens: int = 2048,
) -> str:
    """通用 LLM 对话"""
    client = get_llm_client()
    try:
        response = await client.chat.completions.create(
            model=model or settings.LLM_MODEL,
            temperature=temperature,
            max_tokens=max_tokens,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_message},
            ],
        )
        return response.choices[0].message.content or ""
    except Exception as e:
        logger.error(f"LLM 调用失败: {e}")
        return f"[LLM Error] {str(e)}"


async def chat_with_tools(
    system_prompt: str,
    user_message: str,
    tools: list[dict],
    model: str | None = None,
) -> dict:
    """带工具调用的 LLM 对话 (Function Calling)"""
    client = get_llm_client()
    try:
        response = await client.chat.completions.create(
            model=model or settings.LLM_MODEL,
            temperature=0.1,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_message},
            ],
            tools=tools,
            tool_choice="auto",
        )
        msg = response.choices[0].message
        if msg.tool_calls:
            return {
                "type": "tool_call",
                "calls": [
                    {"name": tc.function.name, "arguments": tc.function.arguments}
                    for tc in msg.tool_calls
                ],
            }
        return {"type": "text", "content": msg.content or ""}
    except Exception as e:
        logger.error(f"LLM 工具调用失败: {e}")
        return {"type": "error", "content": str(e)}


async def get_embedding(text: str) -> list[float]:
    """文本向量化"""
    client = get_llm_client()
    response = await client.embeddings.create(
        model=settings.EMBEDDING_MODEL,
        input=text,
    )
    return response.data[0].embedding
