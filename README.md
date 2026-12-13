# RegionProtect

RegionProtect is an [Endstone](https://github.com/EndstoneMC/endstone) plugin for defining and protecting cuboid regions in Minecraft Bedrock worlds. Select two positions, create a region, and configure its protection rules through in-game forms.

## Features

- Create, edit, list, and delete named regions.
- Protect block placement and breaking, containers, PvP, passive and hostile mob spawning, player damage, chat, and selected commands.
- Block explosions, fire spread, liquid flow, and piston movement from affecting protected blocks.
- Temporarily let a player bypass region protections.
- Store regions as JSON and reload changes when the data file changes.
- English and French messages, with configurable denial notifications.

## Requirements

- Python 3.10 or later.
- An Endstone server compatible with plugin API version `0.11`.

## Installation


1. Download the latest `endstone_regionprotect-<version>-py3-none-any.whl` from [Releases](https://github.com/CircuitCrafter2/RegionProtect/releases).
2. Drop the `.whl` file into the `plugins/` folder of your Endstone server.
3. Restart the server.
4. The plugin generates its `config.toml` on first start.

## Usage

Run these commands in game. Stand at each corner of the area you want to protect:

```text
/region pos1
/region pos2
/region create
```

`/region create` opens a form to set the region name and protection rules. Both positions must be in the same dimension. The selected block coordinates, including the blocks at both corners, are protected.

Other commands:

| Command | Description |
| --- | --- |
| `/region list` | List saved regions, dimensions, and corner coordinates. |
| `/region manage <name>` | Edit a region's name and protection rules. |
| `/region delete <name>` | Delete a region. |
| `/region bypass <on\|off>` | Toggle your own protection bypass. |
| `/region bypass <on\|off> <player>` | Toggle bypass for an online player. |

The `/rg` alias is also available. When regions overlap, a protection rule applies if **any** region covering the location denies that action. Bypass skips player action checks, but does not bypass region checks for explosions, fire, liquid flow, or pistons.

## Permissions

All permissions default to operators (`op`). `region.command.manage` grants the management permissions listed below as child permissions.

| Permission | Allows |
| --- | --- |
| `region.command.manage` | Parent permission for region management. |
| `region.command.manage.list` | Use `/region list`. |
| `region.command.manage.create` | Select positions and create regions. |
| `region.command.manage.manage` | Edit regions. |
| `region.command.manage.delete` | Delete regions. |
| `region.command.bypass` | Toggle protection bypass for yourself or another online player. |

## Configuration and data

On first start, the plugin creates its default configuration in its Endstone data folder:

```toml
# Plugin language: "en" (English) or "fr" (French).
language = "en"

# Show a message when a player action is blocked by a region.
show_denial_messages = true
```

Set `language` to `fr` for French messages. Set `show_denial_messages` to `false` to hide player-facing denial messages; the action is still blocked.

Region definitions are stored in `regions.json` in the same plugin data folder. The plugin creates the file when needed. Back it up before editing it manually.

## Development

Build and install the project in an Endstone server environment with:

```bash
pip install .
```

The plugin entry point is declared in `pyproject.toml` under the `endstone` entry-point group.
