"""In-memory bypass list for online players."""

from endstone import Player
from endstone.command import CommandSender

from ...lang import tr

BYPASS_LIST: dict[str, str] = {}


def bypass(state: bool, target: Player, sender: CommandSender) -> None:
    uuid = str(target.unique_id)
    if state:
        BYPASS_LIST[uuid] = target.name
        sender.send_message(tr("bypass.enabled", name=target.name))
    elif uuid in BYPASS_LIST:
        del BYPASS_LIST[uuid]
        sender.send_message(tr("bypass.disabled", name=target.name))
    else:
        sender.send_message(tr("bypass.not_enabled", name=target.name))


def is_bypassed(player: Player) -> bool:
    return str(player.unique_id) in BYPASS_LIST


def get_bypass_list() -> list[str]:
    return list(BYPASS_LIST.values())
