from __future__ import annotations

import pytest
import yaml

from sub_convert.config import load_config
from sub_convert.config.models import RenderConfig
from sub_convert.mihomo.renderer import load_yaml, render_subscription


def test_render_injects_proxy_names_into_groups() -> None:
    config = load_config("config.example.yaml")
    template = load_yaml(str(config.template.file_path))

    output = render_subscription(
        template=template,
        proxies=[
            {"name": "node-a", "type": "direct"},
            {"name": "node-a", "type": "direct"},
        ],
        render_config=config.render,
    )
    data = yaml.safe_load(output)

    assert [proxy["name"] for proxy in data["proxies"]] == ["node-a", "node-a-2"]
    group_map = {group["name"]: group for group in data["proxy-groups"]}
    assert "node-a" in group_map["🌏️Main Proxy"]["proxies"]
    assert "node-a-2" in group_map["⚖Load Balance"]["proxies"]
    assert "DIRECT" in group_map["🌏️Main Proxy"]["proxies"]


def _render_groups(groups: list[object], render_config: RenderConfig) -> dict:
    output = render_subscription(
        template={"proxy-groups": groups},
        proxies=[{"name": "node-a", "type": "direct"}],
        render_config=render_config,
    )
    return yaml.safe_load(output)


@pytest.mark.parametrize(
    "render_config",
    [
        RenderConfig(),
        RenderConfig(inject_proxy_groups=[]),
        RenderConfig(inject_proxy_groups=None),
    ],
)
def test_render_injects_into_all_groups_when_unset_or_empty(
    render_config: RenderConfig,
) -> None:
    groups: list[object] = [
        {"name": "Custom Group", "proxies": ["DIRECT"]},
        {"name": "Another Group", "type": "select"},
        "not-a-group",
    ]

    data = _render_groups(groups, render_config)

    assert data["proxy-groups"][0]["proxies"] == ["DIRECT", "node-a"]
    assert data["proxy-groups"][1]["proxies"] == ["node-a"]
    assert data["proxy-groups"][2] == "not-a-group"


def test_render_injects_only_into_configured_groups() -> None:
    groups = [
        {"name": "Custom Group", "proxies": ["DIRECT"]},
        {"name": "Other Group", "proxies": ["DIRECT"]},
    ]

    data = _render_groups(groups, RenderConfig(inject_proxy_groups=["Custom Group"]))

    assert data["proxy-groups"][0]["proxies"] == ["DIRECT", "node-a"]
    assert data["proxy-groups"][1]["proxies"] == ["DIRECT"]


def test_render_rejects_non_list_proxy_groups() -> None:
    with pytest.raises(ValueError, match="proxy-groups must be a list"):
        render_subscription(
            template={"proxy-groups": {"name": "Invalid"}},
            proxies=[{"name": "node-a", "type": "direct"}],
            render_config=RenderConfig(),
        )
