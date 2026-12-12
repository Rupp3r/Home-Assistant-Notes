#!/usr/bin/env python3
"""Apply the Home Assistant Notes fork customizations after an upstream sync."""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
INIT = ROOT / "custom_components/home_assistant_notes/__init__.py"
CONST = ROOT / "custom_components/home_assistant_notes/const.py"
CONFIG_FLOW = ROOT / "custom_components/home_assistant_notes/config_flow.py"
STRINGS = ROOT / "custom_components/home_assistant_notes/strings.json"

PANEL_BLOCK = """    # Keep the panel URL registered even when its sidebar entry is hidden.
    # The Lovelace card deep-links to this URL when a user opens a note.
    sidebar_visibility = entry.options.get(
        CONF_SIDEBAR_VISIBILITY, DEFAULT_SIDEBAR_VISIBILITY
    )
    show_sidebar = sidebar_visibility != "hidden"

    await async_register_panel(
        hass,
        frontend_url_path=PANEL_URL,
        webcomponent_name=PANEL_COMPONENT_NAME,
        sidebar_title=PANEL_TITLE if show_sidebar else None,
        sidebar_icon=PANEL_ICON if show_sidebar else None,
        module_url="/home_assistant_notes_panel/home-assistant-notes-panel.js",
        embed_iframe=False,
        require_admin=sidebar_visibility == "admins",
        handle_safe_area=True,
    )
"""

RELOAD_HELPER = """async def async_reload_entry(
    hass: HomeAssistant, entry: NotesConfigEntry
) -> None:
    \"\"\"Reload Home Assistant Notes after its options change.\"\"\"
    await hass.config_entries.async_reload(entry.entry_id)


"""

def ensure_line(source: str, line: str, anchor: str) -> str:
    if line not in source:
        if anchor not in source:
            raise RuntimeError(f"Could not find import anchor: {anchor.strip()}")
        source = source.replace(anchor, anchor + line, 1)
    return source


def patch_init() -> None:
    source = INIT.read_text(encoding="utf-8")
    source = ensure_line(
        source,
        "from homeassistant.components.panel_custom import async_register_panel\n",
        "from homeassistant.components.http import StaticPathConfig\n",
    )

    for name in (
        "CONF_SIDEBAR_VISIBILITY",
        "DEFAULT_SIDEBAR_VISIBILITY",
        "PANEL_TITLE",
        "PANEL_ICON",
        "PANEL_COMPONENT_NAME",
    ):
        line = f"    {name},\n"
        if line not in source:
            source = source.replace("    PANEL_URL,\n", line + "    PANEL_URL,\n", 1)

    if "async_register_panel(" not in source:
        marker = "    add_extra_js_url(hass, CARD_MODULE_URL)\n"
        if marker not in source:
            raise RuntimeError("Could not locate Lovelace card resource registration.")
        source = source.replace(marker, marker + "\n" + PANEL_BLOCK, 1)
    elif "sidebar_visibility = entry.options.get(" not in source:
        pattern = re.compile(
            r"(?m)^    await async_register_panel\(\n"
            r"(?:^        .*\n)+?"
            r"^    \)\n"
        )
        matches = list(pattern.finditer(source))
        if len(matches) != 1:
            raise RuntimeError(
                "Expected exactly one upstream panel registration block; refusing to guess."
            )
        source = pattern.sub(lambda _: PANEL_BLOCK, source, count=1)

    if "add_extra_js_url(hass, CARD_MODULE_URL)" not in source:
        raise RuntimeError("Lovelace card resource registration is missing.")

    if "entry.add_update_listener(async_reload_entry)" not in source:
        marker = '    _LOGGER.info("Home Assistant Notes integration setup complete")'
        if marker not in source:
            raise RuntimeError("Could not find integration setup completion marker.")
        source = source.replace(
            marker,
            "    entry.async_on_unload(entry.add_update_listener(async_reload_entry))\n\n"
            + marker,
            1,
        )

    if "async def async_reload_entry(" not in source:
        marker = "async def async_setup_entry("
        if marker not in source:
            raise RuntimeError("Could not locate async_setup_entry.")
        source = source.replace(marker, RELOAD_HELPER + marker, 1)

    INIT.write_text(source, encoding="utf-8")


def patch_const() -> None:
    source = CONST.read_text(encoding="utf-8")
    if "CONF_SIDEBAR_VISIBILITY =" not in source:
        source = source.replace(
            'DOMAIN = "home_assistant_notes"\n',
            'DOMAIN = "home_assistant_notes"\n'
            'CONF_SIDEBAR_VISIBILITY = "sidebar_visibility"\n'
            'DEFAULT_SIDEBAR_VISIBILITY = "hidden"\n',
            1,
        )
    CONST.write_text(source, encoding="utf-8")


def patch_config_flow() -> None:
    source = CONFIG_FLOW.read_text(encoding="utf-8")
    import_line = "from .options_flow import HomeAssistantNotesOptionsFlow\n"
    if import_line not in source:
        source = source.replace(
            "from .const import DOMAIN\n",
            "from .const import DOMAIN\n" + import_line,
            1,
        )
    if "def async_get_options_flow(" not in source:
        anchor = "    VERSION = 1\n"
        method = (
            "\n"
            "    @staticmethod\n"
            "    def async_get_options_flow(\n"
            "        config_entry: config_entries.ConfigEntry,\n"
            "    ) -> HomeAssistantNotesOptionsFlow:\n"
            "        \"\"\"Return the options flow.\"\"\"\n"
            "        return HomeAssistantNotesOptionsFlow(config_entry)\n"
        )
        if anchor not in source:
            raise RuntimeError("Could not find config flow VERSION anchor.")
        source = source.replace(anchor, anchor + method, 1)
    CONFIG_FLOW.write_text(source, encoding="utf-8")


def patch_strings() -> None:
    data = json.loads(STRINGS.read_text(encoding="utf-8"))
    options = data.setdefault("options", {})
    options["step"] = {
        **options.get("step", {}),
        "init": {
            "title": "Sidebar visibility",
            "description": (
                "Choose who sees the Home Assistant Notes sidebar entry. "
                "Hiding the entry does not disable dashboard note links."
            ),
        },
    }
    STRINGS.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def main() -> None:
    patch_const()
    patch_config_flow()
    patch_init()
    patch_strings()
    print("Applied Notes sidebar visibility options; dashboard deep links remain available.")


if __name__ == "__main__":
    try:
        main()
    except Exception as err:  # noqa: BLE001
        print(f"Patch failed: {err}", file=sys.stderr)
        raise
