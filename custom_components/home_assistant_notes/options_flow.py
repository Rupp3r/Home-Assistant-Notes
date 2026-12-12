"""Options flow for Home Assistant Notes."""
from __future__ import annotations

from typing import Any

import voluptuous as vol

from homeassistant import config_entries
from homeassistant.data_entry_flow import FlowResult
from homeassistant.helpers.selector import (
    SelectOptionDict,
    SelectSelector,
    SelectSelectorConfig,
    SelectSelectorMode,
)

from .const import (
    CONF_SIDEBAR_VISIBILITY,
    DEFAULT_SIDEBAR_VISIBILITY,
)


class HomeAssistantNotesOptionsFlow(config_entries.OptionsFlow):
    """Configure who sees the Notes sidebar entry."""

    def __init__(self, config_entry: config_entries.ConfigEntry) -> None:
        """Initialize the options flow."""
        self.config_entry = config_entry

    async def async_step_init(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        """Manage sidebar visibility."""
        if user_input is not None:
            return self.async_create_entry(title="", data=user_input)

        options = self.config_entry.options
        schema = vol.Schema(
            {
                vol.Required(
                    CONF_SIDEBAR_VISIBILITY,
                    default=options.get(
                        CONF_SIDEBAR_VISIBILITY, DEFAULT_SIDEBAR_VISIBILITY
                    ),
                ): SelectSelector(
                    SelectSelectorConfig(
                        options=[
                            SelectOptionDict(
                                value="hidden",
                                label="Hidden (dashboard links still work)",
                            ),
                            SelectOptionDict(
                                value="admins",
                                label="Administrators only",
                            ),
                            SelectOptionDict(
                                value="all",
                                label="All users",
                            ),
                        ],
                        mode=SelectSelectorMode.DROPDOWN,
                    )
                )
            }
        )
        return self.async_show_form(step_id="init", data_schema=schema)
