"""
Region storage system for Endstone RegionProtect plugin.
Handles JSON serialization/deserialization of protected regions.
"""

import json
import os
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Any


@dataclass
class Coordinate:
    """Represents a 3D coordinate in Minecraft."""
    x: int
    y: int
    z: int

    def to_dict(self) -> Dict[str, int]:
        """Convert coordinate to dictionary."""
        return {"x": self.x, "y": self.y, "z": self.z}

    @classmethod
    def from_dict(cls, data: Dict[str, int]) -> "Coordinate":
        """Create coordinate from dictionary."""
        return cls(x=data["x"], y=data["y"], z=data["z"])


@dataclass
class RegionSettings:
    """Settings for a protected region."""
    allow_place_blocks: bool = True
    allow_break_blocks: bool = True
    allow_open_containers: bool = True
    allow_passive_mobs: bool = True
    allow_hostile_mobs: bool = True
    allow_pvp: bool = True
    damage_immunity: bool = False
    allow_chat_messages: bool = True
    banned_commands: List[str] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        """Convert settings to dictionary."""
        return {
            "allow_place_blocks": self.allow_place_blocks,
            "allow_break_blocks": self.allow_break_blocks,
            "allow_open_containers": self.allow_open_containers,
            "allow_passive_mobs": self.allow_passive_mobs,
            "allow_hostile_mobs": self.allow_hostile_mobs,
            "allow_pvp": self.allow_pvp,
            "damage_immunity": self.damage_immunity,
            "allow_chat_messages": self.allow_chat_messages,
            "banned_commands": self.banned_commands,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "RegionSettings":
        """Create settings from dictionary."""
        return cls(
            allow_place_blocks=data.get("allow_place_blocks", True),
            allow_break_blocks=data.get("allow_break_blocks", True),
            allow_open_containers=data.get("allow_open_containers", True),
            allow_passive_mobs=data.get("allow_passive_mobs", True),
            allow_hostile_mobs=data.get("allow_hostile_mobs", True),
            allow_pvp=data.get("allow_pvp", True),
            damage_immunity=data.get("damage_immunity", False),
            allow_chat_messages=data.get("allow_chat_messages", True),
            banned_commands=data.get("banned_commands", []),
        )


@dataclass
class Region:
    """Represents a protected region."""
    name: str
    corner_a: Coordinate
    corner_b: Coordinate
    settings: RegionSettings
    permission_bypass: List[str] = field(default_factory=list)
    dimension: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        """Convert region to dictionary for JSON serialization."""
        return {
            "name": self.name,
            "corner_a": self.corner_a.to_dict(),
            "corner_b": self.corner_b.to_dict(),
            "dimension": self.dimension,
            "settings": self.settings.to_dict(),
            "permission_bypass": self.permission_bypass,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Region":
        """Create region from dictionary."""
        return cls(
            name=data["name"],
            corner_a=Coordinate.from_dict(data["corner_a"]),
            corner_b=Coordinate.from_dict(data["corner_b"]),
            settings=RegionSettings.from_dict(data["settings"]),
            dimension=data.get("dimension"),
            permission_bypass=data.get("permission_bypass", []),
        )


class RegionStorage:
    """Manages loading and saving regions to JSON file."""

    def __init__(self, data_path: str):
        """
        Initialize region storage.

        Args:
            data_path: Path to the directory where regions.json will be stored
        """
        self.data_path = data_path
        self.file_path = os.path.join(data_path, "regions.json")
        self.regions: Dict[str, Region] = {}

    def _ensure_file_exists(self) -> None:
        """Create empty regions.json if it doesn't exist."""
        os.makedirs(self.data_path, exist_ok=True)
        if not os.path.exists(self.file_path):
            with open(self.file_path, "w") as f:
                json.dump({"regions": []}, f, indent=2)

    def load_all(self) -> Dict[str, Region]:
        """
        Load all regions from JSON file.

        Returns:
            Dictionary of region name to Region object
        """
        self._ensure_file_exists()

        with open(self.file_path, "r") as f:
            data = json.load(f)

        regions = {}
        for region_data in data.get("regions", []):
            region = Region.from_dict(region_data)
            regions[region.name] = region

        self.regions = regions
        return self.regions

    def save_all(self) -> None:
        """Save all loaded regions to JSON file."""
        os.makedirs(self.data_path, exist_ok=True)

        regions_list = [region.to_dict() for region in self.regions.values()]

        with open(self.file_path, "w") as f:
            json.dump({"regions": regions_list}, f, indent=2)

    def add_region(self, region: Region) -> None:
        """
        Add a new region.

        Args:
            region: Region object to add
        """
        self.regions[region.name] = region

    def remove_region(self, name: str) -> bool:
        """
        Remove a region by name.

        Args:
            name: Name of the region to remove

        Returns:
            True if region was removed, False if not found
        """
        if name in self.regions:
            del self.regions[name]
            return True
        return False

    def get_region(self, name: str) -> Optional[Region]:
        """
        Get a region by name.

        Args:
            name: Name of the region to get

        Returns:
            Region object or None if not found
        """
        return self.regions.get(name)

    def update_region(self, name: str, **kwargs) -> bool:
        """
        Update region properties.

        Args:
            name: Name of the region to update
            **kwargs: Properties to update

        Returns:
            True if region was updated, False if not found
        """
        if name not in self.regions:
            return False

        region = self.regions[name]
        for key, value in kwargs.items():
            if hasattr(region, key):
                setattr(region, key, value)
            elif hasattr(region.settings, key):
                setattr(region.settings, key, value)

        return True

    def create_region(
        self,
        name: str,
        corner_a: Dict[str, int],
        corner_b: Dict[str, int],
        dimension: Optional[str] = None,
        **settings_kwargs
    ) -> Region:
        """
        Create a new region with the given parameters.

        Args:
            name: Name of the region
            corner_a: Dictionary with x, y, z coordinates
            corner_b: Dictionary with x, y, z coordinates
            **settings_kwargs: Settings to apply

        Returns:
            The created Region object
        """
        region = Region(
            name=name,
            corner_a=Coordinate.from_dict(corner_a),
            corner_b=Coordinate.from_dict(corner_b),
            settings=RegionSettings(),
            dimension=dimension,
        )

        for key, value in settings_kwargs.items():
            if hasattr(region.settings, key):
                setattr(region.settings, key, value)

        self.regions[name] = region
        return region
