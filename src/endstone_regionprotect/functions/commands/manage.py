"""Form for editing an existing region's name and protection settings."""

import json

from endstone import Player
from endstone.form import ModalForm, TextInput, Toggle

from ...lang import tr
from ..data.region import RegionStorage


def _handle_form_response(player: Player, json_data: str, data_path: str, old_name: str) -> None:
    try:
        values = json.loads(json_data)
        if isinstance(values, list):
            values = dict(enumerate(values))
        elif isinstance(values, dict):
            values = {int(key): value for key, value in values.items()}

        new_name = values.get(0, old_name)
        if not isinstance(new_name, str) or not new_name.strip():
            player.send_error_message(tr("manage.name_empty"))
            return
        new_name = new_name.strip()

        storage = RegionStorage(data_path)
        storage.load_all()
        region = storage.get_region(old_name)
        if region is None:
            player.send_error_message(tr("manage.not_found", name=old_name))
            return
        if new_name != old_name and storage.get_region(new_name) is not None:
            player.send_error_message(tr("manage.already_exists", name=new_name))
            return

        banned_text = values.get(9, "")
        settings = {
            "allow_place_blocks": not bool(values.get(1, False)),
            "allow_break_blocks": not bool(values.get(2, False)),
            "allow_open_containers": not bool(values.get(3, False)),
            "allow_pvp": not bool(values.get(4, False)),
            "allow_passive_mobs": not bool(values.get(5, False)),
            "allow_hostile_mobs": not bool(values.get(6, False)),
            "damage_immunity": bool(values.get(7, False)),
            "allow_chat_messages": not bool(values.get(8, False)),
            "banned_commands": [item.strip().lstrip("/") for item in banned_text.split(",") if item.strip()],
        }
        region.name = new_name
        for key, value in settings.items():
            setattr(region.settings, key, value)
        if new_name != old_name:
            del storage.regions[old_name]
            storage.regions[new_name] = region
        storage.save_all()
        player.send_message(tr("manage.success", name=new_name))
    except Exception as exc:
        player.send_error_message(tr("manage.error", error=str(exc)))


def manage(player: Player, data_path: str, name: str) -> bool:
    storage = RegionStorage(data_path)
    storage.load_all()
    region = storage.get_region(name)
    if region is None:
        player.send_error_message(tr("manage.not_found", name=name))
        return True

    settings = region.settings
    form = ModalForm(title=tr("manage.form_title", name=region.name))
    form.add_control(TextInput(label=tr("manage.name"), default_value=region.name))
    toggles = (
        ("setting.prevent_build", not settings.allow_place_blocks),
        ("setting.prevent_break", not settings.allow_break_blocks),
        ("setting.prevent_use", not settings.allow_open_containers),
        ("setting.prevent_pvp", not settings.allow_pvp),
        ("setting.prevent_passive_mobs", not settings.allow_passive_mobs),
        ("setting.prevent_hostile_mobs", not settings.allow_hostile_mobs),
        ("setting.damage_immunity", settings.damage_immunity),
        ("setting.prevent_chat", not settings.allow_chat_messages),
    )
    for key, enabled in toggles:
        form.add_control(Toggle(label=tr(key), default_value=enabled))
    form.add_control(TextInput(
        label=tr("setting.banned_commands"),
        placeholder=tr("setting.banned_commands_placeholder"),
        default_value=", ".join(settings.banned_commands),
    ))
    form.on_submit = lambda submitted_player, response: _handle_form_response(
        submitted_player, response, data_path, name
    )
    player.send_form(form)
    return True
