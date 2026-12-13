"""Enforce stored region rules through Endstone events."""

import math
import os
import threading
from typing import Optional

from endstone import Player
from endstone.event import (
    ActorDamageEvent,
    ActorExplodeEvent,
    ActorSpawnEvent,
    BlockBreakEvent,
    BlockExplodeEvent,
    BlockFormEvent,
    BlockFromToEvent,
    BlockPlaceEvent,
    BlockPistonExtendEvent,
    BlockPistonRetractEvent,
    EventPriority,
    PlayerChatEvent,
    PlayerCommandEvent,
    PlayerInteractEvent,
    event_handler,
)
from endstone.plugin import Plugin

from .commands.bypass import is_bypassed
from .data.region import Region, RegionStorage
from ..lang import tr


_PASSIVE_MOBS = {
    "allay", "axolotl", "bat", "bee", "camel", "cat", "chicken", "cod", "cow",
    "armadillo", "dolphin", "donkey", "fox", "frog", "glow_squid", "goat", "happy_ghast", "horse", "iron_golem",
    "llama", "mooshroom", "mule", "ocelot", "panda", "parrot", "pig", "polar_bear",
    "pufferfish", "rabbit", "salmon", "sheep", "skeleton_horse", "sniffer", "snow_golem",
    "squid", "strider", "tadpole", "trader_llama", "tropical_fish", "turtle", "villager",
    "wandering_trader", "wolf", "zombie_horse",
}

_HOSTILE_MOBS = {
    "blaze", "bogged", "breeze", "cave_spider", "creaking", "creeper", "drowned", "elder_guardian",
    "ender_dragon", "enderman", "endermite", "evoker", "ghast", "guardian", "hoglin", "husk",
    "magma_cube", "phantom", "piglin", "piglin_brute", "pillager", "polar_bear", "ravager", "shulker", "silverfish",
    "skeleton", "slime", "stray", "vex", "vindicator", "warden", "witch", "wither",
    "wither_skeleton", "zoglin", "zombie", "zombie_villager", "zombified_piglin",
}

_CONTAINERS = {
    "barrel", "beacon", "blast_furnace", "brewing_stand", "chest", "chiseled_bookshelf",
    "dispenser", "dropper", "ender_chest", "furnace", "hopper", "lectern", "shulker_box",
    "smoker", "trapped_chest",
}

_PLACE_ITEMS = {"flint_and_steel", "fire_charge", "lava_bucket", "powder_snow_bucket", "water_bucket"}


def _dimension_key(dimension: object) -> str:
    return str(getattr(dimension, "name", dimension)).lower()


class RegionProtectionListener:
    """Caches regions and cancels actions denied by any containing region."""

    def __init__(self, plugin: Plugin, data_path: str, show_denial_messages: bool = True) -> None:
        self.plugin = plugin
        self.show_denial_messages = show_denial_messages
        self.storage = RegionStorage(data_path)
        self._lock = threading.RLock()
        self._file_mtime_ns: Optional[int] = None
        self._regions: tuple[Region, ...] = ()
        self._reload()

    def _reload(self) -> None:
        with self._lock:
            self._regions = tuple(self.storage.load_all().values())
            self._file_mtime_ns = os.stat(self.storage.file_path).st_mtime_ns

    def _refresh_if_changed(self) -> None:
        try:
            modified = os.stat(self.storage.file_path).st_mtime_ns
        except OSError:
            return
        if modified != self._file_mtime_ns:
            try:
                self._reload()
            except (OSError, ValueError) as exc:
                self.plugin.logger.error(f"Could not reload region data: {exc}")

    def regions_at(self, location: object) -> tuple[Region, ...]:
        self._refresh_if_changed()
        dimension = _dimension_key(location.dimension)
        x, y, z = math.floor(location.x), math.floor(location.y), math.floor(location.z)
        with self._lock:
            return tuple(
                region
                for region in self._regions
                if (region.dimension is None or region.dimension.lower() == dimension)
                and min(region.corner_a.x, region.corner_b.x) <= x <= max(region.corner_a.x, region.corner_b.x)
                and min(region.corner_a.y, region.corner_b.y) <= y <= max(region.corner_a.y, region.corner_b.y)
                and min(region.corner_a.z, region.corner_b.z) <= z <= max(region.corner_a.z, region.corner_b.z)
            )

    @staticmethod
    def _has_bypass(player: Player) -> bool:
        return is_bypassed(player)

    def _notify_denial(self, player: Player) -> None:
        if self.show_denial_messages:
            player.send_error_message(tr("protection.denied"))

    @event_handler(priority=EventPriority.HIGHEST, ignore_cancelled=True)
    def on_block_place(self, event: BlockPlaceEvent) -> None:
        if self._has_bypass(event.player):
            return
        if any(not region.settings.allow_place_blocks for region in self.regions_at(event.block.location)):
            event.is_cancelled = True
            self._notify_denial(event.player)

    @event_handler(priority=EventPriority.HIGHEST, ignore_cancelled=True)
    def on_block_break(self, event: BlockBreakEvent) -> None:
        if self._has_bypass(event.player):
            return
        if any(not region.settings.allow_break_blocks for region in self.regions_at(event.block.location)):
            event.is_cancelled = True
            self._notify_denial(event.player)

    def _explosion_hits_protected_blocks(self, blocks: list) -> bool:
        return any(
            not region.settings.allow_break_blocks
            for block in blocks
            for region in self.regions_at(block.location)
        )

    @event_handler(priority=EventPriority.HIGHEST, ignore_cancelled=True)
    def on_block_explode(self, event: BlockExplodeEvent) -> None:
        # Avoid assigning BlockList through the Endstone Python binding. On
        # Endstone 0.11.16, assigning ActorExplodeEvent.block_list can segfault.
        if self._explosion_hits_protected_blocks(event.block_list):
            event.is_cancelled = True

    @event_handler(priority=EventPriority.HIGHEST, ignore_cancelled=True)
    def on_actor_explode(self, event: ActorExplodeEvent) -> None:
        if self._explosion_hits_protected_blocks(event.block_list):
            event.is_cancelled = True

    @event_handler(priority=EventPriority.HIGHEST, ignore_cancelled=True)
    def on_block_flow(self, event: BlockFromToEvent) -> None:
        source_regions = self.regions_at(event.block.location)
        destination_regions = self.regions_at(event.to_block.location)
        if any(
            not region.settings.allow_place_blocks or not region.settings.allow_break_blocks
            for region in (*source_regions, *destination_regions)
        ):
            event.is_cancelled = True

    @event_handler(priority=EventPriority.HIGHEST, ignore_cancelled=True)
    def on_fire_spread(self, event: BlockFormEvent) -> None:
        formed_type = event.new_state.type.lower().split(":")[-1]
        if formed_type not in {"fire", "soul_fire"}:
            return
        if any(not region.settings.allow_place_blocks for region in self.regions_at(event.block.location)):
            event.is_cancelled = True

    def _piston_touches_protected_region(self, event: object) -> bool:
        direction = getattr(event.direction, "name", "")
        if direction not in {"DOWN", "EAST", "NORTH", "SOUTH", "UP", "WEST"}:
            return False
        block = event.block
        return any(
            not region.settings.allow_break_blocks or not region.settings.allow_place_blocks
            for distance in range(14)
            for region in self.regions_at(block.get_relative(event.direction, distance).location)
        )

    @event_handler(priority=EventPriority.HIGHEST, ignore_cancelled=True)
    def on_piston_extend(self, event: BlockPistonExtendEvent) -> None:
        if self._piston_touches_protected_region(event):
            event.is_cancelled = True

    @event_handler(priority=EventPriority.HIGHEST, ignore_cancelled=True)
    def on_piston_retract(self, event: BlockPistonRetractEvent) -> None:
        if self._piston_touches_protected_region(event):
            event.is_cancelled = True

    @event_handler(priority=EventPriority.HIGHEST, ignore_cancelled=True)
    def on_container_interact(self, event: PlayerInteractEvent) -> None:
        if self._has_bypass(event.player) or not event.has_block:
            return
        if getattr(event.action, "name", "") != "RIGHT_CLICK_BLOCK":
            return
        block = event.block
        block_type = block.type.lower().split(":")[-1]
        if block_type not in _CONTAINERS and not block_type.endswith("_shulker_box"):
            return
        if any(not region.settings.allow_open_containers for region in self.regions_at(block.location)):
            event.is_cancelled = True
            self._notify_denial(event.player)

    @event_handler(priority=EventPriority.HIGHEST, ignore_cancelled=True)
    def on_special_block_place(self, event: PlayerInteractEvent) -> None:
        if self._has_bypass(event.player) or not event.has_block or not event.has_item:
            return
        if getattr(event.action, "name", "") != "RIGHT_CLICK_BLOCK":
            return
        item_id = event.item.type.id.lower().split(":")[-1]
        if item_id not in _PLACE_ITEMS:
            return
        target = event.block.get_relative(event.block_face)
        if any(not region.settings.allow_place_blocks for region in self.regions_at(target.location)):
            event.is_cancelled = True
            self._notify_denial(event.player)

    @event_handler(priority=EventPriority.HIGHEST, ignore_cancelled=True)
    def on_actor_damage(self, event: ActorDamageEvent) -> None:
        victim = event.actor
        victim_is_player = isinstance(victim, Player)
        victim_bypassed = victim_is_player and self._has_bypass(victim)
        victim_regions = () if victim_bypassed else self.regions_at(victim.location)

        if victim_is_player and not victim_bypassed:
            if any(region.settings.damage_immunity for region in victim_regions):
                event.is_cancelled = True
                source = event.damage_source
                attacker = source.actor or source.damaging_actor
                if isinstance(attacker, Player):
                    self._notify_denial(attacker)
                return

        source = event.damage_source
        attacker = source.actor or source.damaging_actor
        if not victim_is_player or not isinstance(attacker, Player):
            return

        attacker_regions = () if self._has_bypass(attacker) else self.regions_at(attacker.location)
        if any(not region.settings.allow_pvp for region in (*victim_regions, *attacker_regions)):
            event.is_cancelled = True
            self._notify_denial(attacker)

    @event_handler(priority=EventPriority.HIGHEST, ignore_cancelled=True)
    def on_actor_spawn(self, event: ActorSpawnEvent) -> None:
        actor = event.actor
        mob_type = actor.type.lower().split(":")[-1]
        if mob_type in _PASSIVE_MOBS:
            setting = "allow_passive_mobs"
        elif mob_type in _HOSTILE_MOBS:
            setting = "allow_hostile_mobs"
        else:
            return
        if any(not getattr(region.settings, setting) for region in self.regions_at(actor.location)):
            event.is_cancelled = True

    @event_handler(priority=EventPriority.HIGHEST, ignore_cancelled=True)
    def on_player_chat(self, event: PlayerChatEvent) -> None:
        player = event.player
        if self._has_bypass(player):
            return
        if any(not region.settings.allow_chat_messages for region in self.regions_at(player.location)):
            event.is_cancelled = True
            self._notify_denial(player)

    @event_handler(priority=EventPriority.HIGHEST, ignore_cancelled=True)
    def on_player_command(self, event: PlayerCommandEvent) -> None:
        player = event.player
        if self._has_bypass(player):
            return
        regions = self.regions_at(player.location)
        if not regions:
            return
        command_parts = event.command.strip().lstrip("/").split(maxsplit=1)
        if not command_parts:
            return
        command = command_parts[0].lower()
        command = command.rsplit(":", 1)[-1]
        banned = {
            item.strip().lstrip("/").split(maxsplit=1)[0].lower().rsplit(":", 1)[-1]
            for region in regions
            for item in region.settings.banned_commands
            if item.strip()
        }
        if command in banned:
            event.is_cancelled = True
            self._notify_denial(player)
