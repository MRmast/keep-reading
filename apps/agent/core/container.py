"""依赖注入容器"""
from typing import Any, Callable


class Container:
    def __init__(self):
        self._singletons: dict[str, Any] = {}
        self._factories: dict[str, Callable[[], Any]] = {}

    def register_singleton(self, name: str, instance: Any) -> None:
        self._singletons[name] = instance

    def register_factory(self, name: str, factory: Callable[[], Any]) -> None:
        self._factories[name] = factory

    def resolve(self, name: str) -> Any:
        if name in self._singletons:
            return self._singletons[name]
        if name in self._factories:
            instance = self._factories[name]()
            self._singletons[name] = instance
            return instance
        raise KeyError(f"No registration for '{name}'")

    def has(self, name: str) -> bool:
        return name in self._singletons or name in self._factories

    def clear(self) -> None:
        self._singletons.clear()
        self._factories.clear()


# Global container
container = Container()
