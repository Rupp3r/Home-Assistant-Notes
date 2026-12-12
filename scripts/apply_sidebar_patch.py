#!/usr/bin/env python3
"""Remove the Home Assistant Notes sidebar panel while preserving the Lovelace card."""
from pathlib import Path
import re
import sys

path = Path("custom_components/home_assistant_notes/__init__.py")
source = path.read_text(encoding="utf-8")

pattern = re.compile(
    r"(?m)^    await async_register_panel\(\n"
    r"(?:        .*\n)+?"
    r"    \)\n"
)
matches = list(pattern.finditer(source))
if len(matches) > 1:
    sys.exit("Expected at most one sidebar registration block; refusing to guess.")

if matches:
    source = pattern.sub("", source, count=1)

source = source.replace(
    "from homeassistant.components.panel_custom import async_register_panel\n", ""
)
for name in ("    PANEL_TITLE,\n", "    PANEL_ICON,\n", "    PANEL_COMPONENT_NAME,\n"):
    source = source.replace(name, "")

if "async_register_panel(" in source:
    sys.exit("Sidebar registration remains; patch did not apply.")
if "add_extra_js_url(hass, CARD_MODULE_URL)" not in source:
    sys.exit("Lovelace card resource registration is missing; refusing to continue.")

path.write_text(source, encoding="utf-8")
print("Sidebar panel disabled; Lovelace card registration preserved.")
