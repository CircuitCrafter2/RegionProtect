"""Create a protected region using an Endstone modal form."""

import json

from endstone import Player
from endstone.form import ModalForm, TextInput, Toggle

from ...lang import tr
from ..data.region import RegionStorage
from .pos import getpos


def _handle_form_response(player: Player, json_data: str, positions: dict, data_path: str) -> None:
    try:
        values = json.loads(json_data)
        if isinstance(values, list):
            values = dict(enumerate(values))

        region_name = values.get(0, "").strip()
        if not region_name:
            player.send_error_message(tr("create.name_empty"))
            return

        storage = RegionStorage(data_path)
        storage.load_all()
        if storage.get_region(region_name) is not None:
            player.send_error_message(tr("create.already_exists", name=region_name))
            return

        banned_text = values.get(9, "").strip()
        banned_commands = [item.strip().lstrip("/") for item in banned_text.split(",") if item.strip()]
        storage.create_region(
            name=region_name,
            corner_a={key: int(positions[f"{key}1"]) for key in ("x", "y", "z")},
            corner_b={key: int(positions[f"{key}2"]) for key in ("x", "y", "z")},
            dimension=getattr(positions["dimension1"], "name", str(positions["dimension1"])).lower(),
            allow_place_blocks=not bool(values.get(1, False)),
            allow_break_blocks=not bool(values.get(2, False)),
            allow_open_containers=not bool(values.get(3, False)),
            allow_pvp=not bool(values.get(4, False)),
            allow_passive_mobs=not bool(values.get(5, False)),
            allow_hostile_mobs=not bool(values.get(6, False)),
            damage_immunity=bool(values.get(7, False)),
            allow_chat_messages=not bool(values.get(8, False)),
            banned_commands=banned_commands,
        )
        storage.save_all()
        player.send_message(tr("create.success", name=region_name))
    except Exception as exc:
        player.send_error_message(tr("create.error", error=str(exc)))


def create(player: Player, data_path: str) -> bool:
    positions = getpos(player)
    if positions is None:
        player.send_error_message(tr("create.positions_required"))
        return True
    if positions["dimension1"] != positions["dimension2"]:
        player.send_error_message(tr("create.dimensions_mismatch"))
        return True

    form = ModalForm(title=tr("create.form_title"))
    form.add_control(TextInput(label=tr("create.region_name"), placeholder=tr("create.name_placeholder")))
    for key in (
        "setting.prevent_build",
        "setting.prevent_break",
        "setting.prevent_use",
        "setting.prevent_pvp",
        "setting.prevent_passive_mobs",
        "setting.prevent_hostile_mobs",
        "setting.damage_immunity",
        "setting.prevent_chat",
    ):
        form.add_control(Toggle(label=tr(key), default_value=False))
    form.add_control(TextInput(
        label=tr("setting.banned_commands"),
        placeholder=tr("setting.banned_commands_placeholder"),
    ))
    form.on_submit = lambda submitted_player, response: _handle_form_response(
        submitted_player, response, positions, data_path
    )
    player.send_form(form)
    return True
