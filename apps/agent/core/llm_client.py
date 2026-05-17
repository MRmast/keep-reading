"""手动 LLM 客户端"""
import json
from abc import abstractmethod
from typing import AsyncIterator

import httpx

from application.ports.infrastructure import ILLMClient


class LLMClient(ILLMClient):
    @abstractmethod
    async def complete(self, messages: list[dict], **kwargs) -> str:
        pass

    @abstractmethod
    async def stream(self, messages: list[dict], **kwargs) -> AsyncIterator[str]:
        pass

    @abstractmethod
    async def close(self) -> None:
        pass


class OpenAIClient(LLMClient):
    def __init__(self, api_key: str, base_url: str = "", model: str = "gpt-4o-mini"):
        self.api_key = api_key
        self.base_url = base_url or "https://api.openai.com/v1"
        self.model = model
        self._http = httpx.AsyncClient(timeout=120.0)

    async def complete(self, messages: list[dict], **kwargs) -> str:
        payload = {
            "model": kwargs.get("model", self.model),
            "messages": messages,
            "temperature": kwargs.get("temperature", 0.3),
        }
        if "response_format" in kwargs:
            payload["response_format"] = kwargs["response_format"]
        response = await self._http.post(
            f"{self.base_url}/chat/completions",
            headers={"Authorization": f"Bearer {self.api_key}", "Content-Type": "application/json"},
            json=payload,
        )
        response.raise_for_status()
        data = response.json()
        return data["choices"][0]["message"]["content"]

    async def stream(self, messages: list[dict], **kwargs) -> AsyncIterator[str]:
        payload = {
            "model": kwargs.get("model", self.model),
            "messages": messages,
            "temperature": kwargs.get("temperature", 0.3),
            "stream": True,
        }
        async with self._http.stream(
            "POST",
            f"{self.base_url}/chat/completions",
            headers={"Authorization": f"Bearer {self.api_key}", "Content-Type": "application/json"},
            json=payload,
        ) as response:
            response.raise_for_status()
            async for line in response.aiter_lines():
                if line.startswith("data: "):
                    chunk = line[6:]
                    if chunk == "[DONE]":
                        break
                    try:
                        data = json.loads(chunk)
                        delta = data["choices"][0]["delta"]
                        if "content" in delta:
                            yield delta["content"]
                    except (json.JSONDecodeError, KeyError):
                        continue

    async def close(self) -> None:
        await self._http.aclose()


class FallbackLLMClient(LLMClient):
    """多 LLM 自动降级客户端

    按配置顺序尝试多个 LLM，主模型失败后自动切换到备用模型。
    适用于 complete 和 stream 两种调用模式。
    """

    def __init__(self, clients: list[LLMClient]):
        if not clients:
            raise ValueError("At least one LLM client is required")
        self.clients = clients
        self._current = 0

    async def complete(self, messages: list[dict], **kwargs) -> str:
        last_error = None
        for i, client in enumerate(self.clients):
            try:
                result = await client.complete(messages, **kwargs)
                self._current = i
                return result
            except Exception as e:
                last_error = e
                continue
        raise last_error

    async def stream(self, messages: list[dict], **kwargs) -> AsyncIterator[str]:
        last_error = None
        for i, client in enumerate(self.clients):
            try:
                gen = client.stream(messages, **kwargs)
                first_chunk = ""
                async for chunk in gen:
                    first_chunk = chunk
                    break

                self._current = i

                async def _wrapped(g=gen, fc=first_chunk):
                    if fc:
                        yield fc
                    async for chunk in g:
                        yield chunk

                return _wrapped()
            except StopAsyncIteration:
                self._current = i
                async def _empty():
                    return
                    yield
                return _empty()
            except Exception as e:
                last_error = e
                continue
        raise last_error

    async def close(self) -> None:
        for client in self.clients:
            await client.close()


class RoutingLLMClient(LLMClient):
    """双模型路由客户端

    根据任务复杂度自动选择使用 Flash 模型（快速/低成本）
    或 Deep 模型（深度思考/高质量）。
    """

    def __init__(self, flash_client: LLMClient, deep_client: LLMClient):
        self.flash = flash_client
        self.deep = deep_client

    async def complete(self, messages: list[dict], **kwargs) -> str:
        model_type = kwargs.pop("model_type", "flash")
        client = self.deep if model_type == "deep" else self.flash
        return await client.complete(messages, **kwargs)

    async def stream(self, messages: list[dict], **kwargs) -> AsyncIterator[str]:
        model_type = kwargs.pop("model_type", "flash")
        client = self.deep if model_type == "deep" else self.flash
        return await client.stream(messages, **kwargs)

    async def close(self) -> None:
        await self.flash.close()
        await self.deep.close()


class LLMClientFactory:
    @staticmethod
    def create(provider: str, api_key: str, base_url: str = "", model: str = "") -> LLMClient:
        if provider in ("openai", "deepseek", "科技云"):
            return OpenAIClient(api_key, base_url, model)
        raise ValueError(f"Unsupported LLM provider: {provider}")

    @staticmethod
    def create_from_config(config) -> LLMClient:
        """从 Config 创建 LLMClient，支持自动降级"""
        clients = [LLMClientFactory.create(
            config.llm.provider,
            config.llm.api_key,
            config.llm.base_url,
            config.llm.model,
        )]
        for fallback in config.llm_fallbacks:
            clients.append(LLMClientFactory.create(
                fallback.provider,
                fallback.api_key,
                fallback.base_url,
                fallback.model,
            ))
        if len(clients) == 1:
            return clients[0]
        return FallbackLLMClient(clients)

    @staticmethod
    def create_routing_client(config) -> LLMClient:
        """创建支持双模型路由的 LLMClient

        如果 llm_flash / llm_deep 与主 llm 不同，则创建 RoutingLLMClient。
        否则退化为普通的 FallbackLLMClient。
        """
        primary = LLMClientFactory.create_from_config(config)

        flash_same = (
            config.llm_flash.provider == config.llm.provider
            and config.llm_flash.model == config.llm.model
            and config.llm_flash.api_key == config.llm.api_key
        )
        deep_same = (
            config.llm_deep.provider == config.llm.provider
            and config.llm_deep.model == config.llm.model
            and config.llm_deep.api_key == config.llm.api_key
        )

        if flash_same and deep_same:
            return primary

        flash = primary if flash_same else LLMClientFactory.create(
            config.llm_flash.provider,
            config.llm_flash.api_key,
            config.llm_flash.base_url,
            config.llm_flash.model,
        )
        deep = primary if deep_same else LLMClientFactory.create(
            config.llm_deep.provider,
            config.llm_deep.api_key,
            config.llm_deep.base_url,
            config.llm_deep.model,
        )
        return RoutingLLMClient(flash, deep)
