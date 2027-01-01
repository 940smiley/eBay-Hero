from dataclasses import dataclass


@dataclass(frozen=True)
class PluginManifest:
    id: str
    name: str
    version: str
    requires: list[str]
    entitlements: list[str]


class PluginRegistry:
    def __init__(self) -> None:
        self._plugins: dict[str, PluginManifest] = {}

    def register(self, manifest: PluginManifest) -> None:
        self._plugins[manifest.id] = manifest

    def all(self) -> list[PluginManifest]:
        return list(self._plugins.values())


registry = PluginRegistry()
registry.register(PluginManifest("evaluate", "Evaluate", "0.1.0", [], ["valuation.read", "valuation.run"]))
registry.register(
    PluginManifest(
        "lister",
        "Lister",
        "0.1.0",
        ["evaluate"],
        ["listing.read", "listing.write", "listing.publish"],
    )
)
registry.register(PluginManifest("vision", "Vision", "0.1.0", [], ["vision.read", "vision.run"]))
