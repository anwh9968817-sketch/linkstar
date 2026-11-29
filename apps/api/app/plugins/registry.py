from .contracts import Binding, Connector, PluginError, Strategy, fingerprint


class Registry:
    def __init__(self, plugins):
        self._plugins = {}
        for plugin in plugins:
            expected_kind = "strategy" if isinstance(plugin, Strategy) else "connector"
            if (
                not isinstance(plugin, (Strategy, Connector))
                or plugin.manifest.kind != expected_kind
            ):
                raise PluginError("PLUGIN_KIND_MISMATCH")
            if (
                not plugin.manifest.departments
                or not plugin.manifest.capabilities
                or not plugin.manifest.data_modes
            ):
                raise PluginError("PLUGIN_REQUIREMENT_INVALID")
            key = plugin.manifest.id
            if key in self._plugins:
                raise PluginError("PLUGIN_DUPLICATE")
            if isinstance(plugin, Strategy) and len(plugin.manifest.capabilities) != 1:
                raise PluginError("PLUGIN_REQUIREMENT_INVALID")
            self._plugins[key] = plugin
        # Freeze hashes with the loaded deployment, not with later edits to files on disk.
        self._fingerprints = {id: fingerprint(p) for id, p in self._plugins.items()}
        self._defaults = {}
        for plugin in self._plugins.values():
            if isinstance(plugin, Strategy) and plugin.default:
                if plugin.template in self._defaults:
                    raise PluginError("PLUGIN_DEFAULT_DUPLICATE")
                self._defaults[plugin.template] = plugin.manifest.id

    def all(self):
        return tuple(self._plugins.values())

    def get(self, id):
        if id not in self._plugins:
            raise PluginError("PLUGIN_NOT_REGISTERED")
        return self._plugins[id]

    def default(self, template):
        if template not in self._defaults:
            raise PluginError("PLUGIN_TEMPLATE_UNSUPPORTED")
        return self.get(self._defaults[template])

    def binding(self, id):
        m = self.get(id).manifest
        return Binding(
            id=m.id, name=m.name, version=m.version, fingerprint=self._fingerprints[id]
        )

    def resolve(self, plan, template):
        strategy, connector = self.get(plan.strategy.id), self.get(plan.connector.id)
        if not isinstance(strategy, Strategy) or not isinstance(connector, Connector):
            raise PluginError("PLUGIN_KIND_MISMATCH")
        if strategy.template != template:
            raise PluginError("PLUGIN_TEMPLATE_MISMATCH")
        for plugin, pinned in [(strategy, plan.strategy), (connector, plan.connector)]:
            if (
                plugin.manifest.version != pinned.version
                or self._fingerprints[plugin.manifest.id] != pinned.fingerprint
            ):
                raise PluginError("PLUGIN_VERSION_UNAVAILABLE")
        if (
            plan.capability != strategy.manifest.capabilities[0]
            or plan.capability not in connector.manifest.capabilities
        ):
            raise PluginError("PLUGIN_CAPABILITY_MISSING")
        if not set(strategy.manifest.departments).issubset(
            connector.manifest.departments
        ):
            raise PluginError("PLUGIN_DEPARTMENT_MISMATCH")
        if (
            plan.data_mode not in strategy.manifest.data_modes
            or plan.data_mode not in connector.manifest.data_modes
        ):
            raise PluginError("PLUGIN_DATA_MODE_MISMATCH")
        return strategy, connector


from .builtin import builtins

REGISTRY = Registry(builtins())
