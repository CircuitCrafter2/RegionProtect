import traceback
import threading

from importlib.metadata import PackageNotFoundError
from importlib.metadata import version as package_version
import requests
from packaging.version import InvalidVersion
from packaging.version import parse as parse_version

from endstone import Player
from endstone.command import Command, CommandSender
from endstone.plugin import Plugin

from .lang import set_language, tr
from .functions.commands import bypass, create, delete, manage, pos
from .functions.commands import list as region_list
from .functions.protection import RegionProtectionListener


class RegionProtectPlugin(Plugin):
    prefix = "RegionProtect"
    api_version = "0.11"

    commands = {
        "region": {
            "description": "Manage protected regions",
            "usages": [
                "/region (list|pos1|pos2|create)<action>",
                "/region (manage|delete)<action> <name: string>",
                "/region bypass (on|off|true|false)<state> [target: target]",
            ],
            "permissions": ["region.command.manage"],
            "aliases": ["rg"],
        },
    }

    permissions = {
        "region.command.manage": {
            "description": "Allow users to manage regions.",
            "default": "op",
            "children": {
                "region.command.manage.list": True,
                "region.command.manage.create": True,
                "region.command.manage.manage": True,
                "region.command.manage.delete": True,
            },
        },
        "region.command.manage.list": {"description": "List regions.", "default": "op"},
        "region.command.manage.create": {"description": "Create regions.", "default": "op"},
        "region.command.manage.manage": {"description": "Edit regions.", "default": "op"},
        "region.command.manage.delete": {"description": "Delete regions.", "default": "op"},
        "region.command.bypass": {"description": "Bypass region protections.", "default": "op"},
    }

    def on_enable(self) -> None:
        self.save_default_config()
        config = self.reload_config()
        selected_language = set_language(str(config.get("language", "en")))
        self.protection_listener = RegionProtectionListener(
            self,
            str(self.data_folder),
            show_denial_messages=bool(config.get("show_denial_messages", True)),
        )
        self.register_events(self.protection_listener)
        self.logger.info(f"RegionProtect enabled (language: {selected_language}).")
        threading.Thread(target=self.check_for_updates, name="regionprotect-update-check", daemon=True).start()

    def on_disable(self) -> None:
        self.logger.info("RegionProtect disabled.")

    def on_command(self, sender: CommandSender, command: Command, args: list[str]) -> bool:
        if command.name != "region":
            return False
        if not args:
            sender.send_message(tr("command.help"))
            return True

        action = args[0].lower()
        data_path = str(self.data_folder)

        if action == "bypass":
            if not sender.has_permission("region.command.bypass"):
                sender.send_error_message(tr("command.permission_denied"))
                return True
            if len(args) not in (2, 3):
                sender.send_error_message(tr("command.bypass_usage"))
                return True
            if args[1].lower() not in {"on", "off", "true", "false"}:
                sender.send_error_message(tr("command.bypass_invalid_state"))
                return True
            state = args[1].lower() in {"on", "true"}
            if len(args) == 3:
                target = sender.server.get_player(args[2])
                if target is None:
                    sender.send_error_message(tr("command.player_not_found", name=args[2]))
                    return True
            elif isinstance(sender, Player):
                target = sender
            else:
                sender.send_error_message(tr("command.console_target_required"))
                return True
            bypass.bypass(state, target, sender)
            return True

        if action in {"pos1", "pos2"}:
            if not sender.has_permission("region.command.manage.create"):
                sender.send_error_message(tr("command.permission_denied"))
                return True
            if not isinstance(sender, Player):
                sender.send_error_message(tr("command.in_game_only"))
                return True
            position = 1 if action == "pos1" else 2
            pos.setpos(position, sender)
            sender.send_message(tr("command.position_selected", position=position))
            return True

        if action == "list":
            if len(args) != 1:
                sender.send_error_message(tr("command.list_usage"))
                return True
            if not sender.has_permission("region.command.manage.list"):
                sender.send_error_message(tr("command.permission_denied"))
                return True
            return region_list.list_regions(sender, data_path)

        routes = {
            "create": ("region.command.manage.create", create.create, False),
            "manage": ("region.command.manage.manage", manage.manage, True),
            "delete": ("region.command.manage.delete", delete.delete, True),
        }
        route = routes.get(action)
        if route is None:
            sender.send_error_message(tr("command.unknown_action", action=action))
            return True

        permission, handler, takes_name = route
        if not sender.has_permission(permission):
            sender.send_error_message(tr("command.permission_denied"))
            return True
        if len(args) != (2 if takes_name else 1):
            suffix = " <name>" if takes_name else ""
            sender.send_error_message(tr("command.action_usage", action=action, suffix=suffix))
            return True
        if not isinstance(sender, Player):
            sender.send_error_message(tr("command.in_game_only"))
            return True
        try:
            if takes_name:
                return handler(sender, data_path, args[1])
            handler(sender, data_path)
            return True
        except Exception:
            self.logger.error(f"Error while running '{action}':\n{traceback.format_exc()}")
            sender.send_error_message(tr("command.internal_error", action=action))
            return True

    #---------------------------------------
    #             Update check
    #---------------------------------------

    def _current_version(self):
        """Version du plugin : celle d'Endstone si elle existe, sinon celle du paquet."""
        version = getattr(self, "version", None)
        if version:
            return str(version)
        try:
            return package_version("endstone-regionprotect")
        except PackageNotFoundError:
            return None

    def check_for_updates(self):
        try:
            current_version = self._current_version()
            if current_version is None:
                self.logger.warning("Unable to determine the plugin version, update check skipped")
                return

            repo_url = (
                "https://api.github.com/repos/CircuitCrafter2/RegionProtect/releases/latest"
            )
            response = requests.get(repo_url, timeout=5)

            if response.status_code != 200:
                self.logger.error(f"Unable to check for updates (HTTP Code: {response.status_code})")
                return

            data = response.json()
            latest_tag = data.get("tag_name")
            if not latest_tag:
                self.logger.warning("The latest GitHub release has no tag name, update check skipped")
                return

            # Tag non standard (ex: "release-final") : on ignore au lieu de lever une erreur
            latest_version = str(latest_tag).strip().lstrip("vV")
            try:
                latest = parse_version(latest_version)
                current = parse_version(current_version)
            except InvalidVersion:
                self.logger.warning(
                    f"Cannot compare versions (release tag: '{latest_tag}', current: '{current_version}'), update check skipped"
                )
                return

            if latest > current:
                self.logger.warning(f"A new version is available: {latest_version} (Current: {current_version})")
                self.logger.warning(f"You can download it here: {data.get('html_url')}")
            else:
                self.logger.info(f"Your plugin is up to date (version {current_version}).")
        except Exception as e:
            self.logger.error(f"Error checking for update: {e}")