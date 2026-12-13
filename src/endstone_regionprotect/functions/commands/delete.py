"""Region deletion command handler."""

from endstone import Player

from ...lang import tr
from ..data.region import RegionStorage


def delete(player: Player, data_path: str, name: str) -> bool:
    storage = RegionStorage(data_path)
    storage.load_all()
    if not storage.remove_region(name):
        player.send_error_message(tr("delete.not_found", name=name))
        return True
    storage.save_all()
    player.send_message(tr("delete.success", name=name))
    return True
