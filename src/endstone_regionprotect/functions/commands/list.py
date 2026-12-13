"""List saved regions."""

from endstone.command import CommandSender

from ..data.region import RegionStorage
from ...lang import tr


def list_regions(sender: CommandSender, data_path: str) -> bool:
    regions = RegionStorage(data_path).load_all()
    if not regions:
        sender.send_message(tr("list.empty"))
        return True
    for region in regions.values():
        a, b = region.corner_a, region.corner_b
        dimension = region.dimension
        if dimension is None:
            dimension_label = tr("dimension.all")
        else:
            dimension_key = dimension.lower().rsplit(":", 1)[-1].replace(" ", "_")
            dimension_translation = {
                "overworld": "dimension.overworld",
                "nether": "dimension.nether",
                "the_end": "dimension.end",
                "end": "dimension.end",
            }.get(dimension_key)
            dimension_label = tr(dimension_translation) if dimension_translation else dimension
        sender.send_message(
            tr(
                "list.row",
                name=region.name,
                dimension=dimension_label,
                x1=a.x,
                y1=a.y,
                z1=a.z,
                x2=b.x,
                y2=b.y,
                z2=b.z,
            )
        )
    return True
