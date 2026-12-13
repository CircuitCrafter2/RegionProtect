import math
from endstone import Player
from typing import Literal

POS1: dict[str, dict] = {}
POS2: dict[str, dict] = {}

def setpos(pos: Literal[1, 2], player: Player) -> bool:
    loc = player.location
    position = {
        "x": math.floor(loc.x),
        "y": math.floor(loc.y),
        "z": math.floor(loc.z),
        "dimension": loc.dimension,
    }
    uuid = str(player.unique_id)
    if pos == 1:
        POS1[uuid] = position
    elif pos == 2:
        POS2[uuid] = position
    else:
        return False
    return True

def getpos(player: Player):
    uuid = str(player.unique_id)
    position1 = POS1.get(uuid)
    position2 = POS2.get(uuid)
    if position1 is None or position2 is None:
        return None

    return {
        "x1": position1["x"],
        "y1": position1["y"],
        "z1": position1["z"],
        "x2": position2["x"],
        "y2": position2["y"],
        "z2": position2["z"],
        "dimension1": position1["dimension"],
        "dimension2": position2["dimension"],
    }
