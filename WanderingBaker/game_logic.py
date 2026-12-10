"""Contains game logic for CS120 Final Project: The Wandering Baker"""
import pygame
import json
from random import randint
from pathlib import Path
 
 
def get_items() -> dict:
    """Opens file "items.json" and returns it as a dicitonary"""
    script_dir = Path(__file__).parent
    file_path = script_dir / "items.json"
 
    with open(file_path, "r", encoding="utf-8") as file:
        items = json.load(file)
 
    return items
 
def get_baked_items() -> dict:
    """Opens file "baked_items.json" and returns it as a dicitonary"""
    script_dir = Path(__file__).parent
    file_path = script_dir / "baked_items.json"
 
    with open(file_path, "r", encoding="utf-8") as file:
        items = json.load(file)
 
    return items
 
def get_items_sorted_location() -> dict[str, list[tuple[str, int]]]:
    """Returns a dictionary of the items in ITEMS grouped in lists in accordance to their location key"""
    keys = list(ITEMS.keys())
    values = list(ITEMS.values())
 
    forest_items = []
    orchard_items = []
    farm_items = []
 
    for i, item in enumerate(values):
        if item["found"] == "forest":
            forest_items.append((keys[i], item["rarity"]))
 
        elif item["found"] == "orchard":
            orchard_items.append((keys[i], item["rarity"]))
 
        elif item["found"] == "farm":
            farm_items.append((keys[i], item["rarity"]))
 
    return {"forest": forest_items, "orchard": orchard_items, "farm": farm_items}
 
ITEMS = get_items() # Dictionary of all in-game items and their properties from items.json
 
BAKED_ITEMS = get_baked_items()
 
MAX_SLOTS = 6   # different items one container can hold
MAX_STACK = 32  # most of a single item in one container
 
# label shown in a menu -> container it sends the item to
MOVES = {"Move to Inventory": "inventory",
         "Move to Cabinet": "cabinet",
         "Move to Fridge": "refrigerator"}
 
LOCATION_ITEMS = get_items_sorted_location()
 
# forage menu label -> the location number location_rng expects
FORAGE_SPOTS = {"Check the Forest": 0,
                "Check the Orchard": 1,
                "Check the Farm": 2}
 
# the intro, one paragraph per press of the right arrow
INTRO_SEGMENTS = [
    "You're a senior at the Woodland Culinary Academy majoring in Pastry Arts. For your final, you're expected to prepare a journal of recipes you've created—a display of what you’ve learned in your years at the academy.",
    "As a student of the Woodland Culinary Academy, you're expected to forage your own ingredients (a skill you learned in CA-101). Find ingredients and fill your journal with as many unique recipes as possible! Your grade depends on it…",
]
CHAR_DELAY_MS = 35  # milliseconds between each typed character
 
SOUNDS = {}  # sound name (file name without .wav) -> pygame Sound, filled in by load_sounds()
 
# region Classes
class StorageScreen:
    """One container (satchel, cabinet, fridge) drawn as a list with an options menu."""
    def __init__(self, player, container, title, scene):
        self.player = player
        self.container = container
        self.title = title
        self.scene = scene  # the shared Scene object, not a string
        self.item_selected = 0
        self.option_selected = 0
 
    @property
    def options(self):
        """The options menu for whatever scene is current, so it can never go stale."""
        keys = list(self.items())
        selected = keys[self.item_selected] if self.item_selected < len(keys) else None
        return make_options(self.container, self.scene.name, selected, self.items().get(selected, 0))
 
    def items(self):
        if self.container == "inventory":
            return self.player.inventory
        elif self.container == "cabinet":
            return self.player.cabinet
        elif self.container == "refrigerator":
            return self.player.refrigerator
 
    def handle_item_key(self, key: int) -> str | None:
        """Moves through the item list. Returns the item's name when selected."""
        keys = list(self.items())
 
        if len(keys) > 0:
            if key == pygame.K_UP:
                self.item_selected = (self.item_selected - 1) % len(keys)
                play_sound("ui_scroll")
            elif key == pygame.K_DOWN:
                self.item_selected = (self.item_selected + 1) % len(keys)
                play_sound("ui_scroll")
            elif key == pygame.K_RIGHT:
                play_sound("ui_advance")
                return keys[self.item_selected]
 
    def handle_option_key(self, key: int) -> int | None:
        """Moves through the options. Returns the option's position when selected."""
        if key == pygame.K_UP:
            self.option_selected = (self.option_selected - 1) % len(self.options)
            play_sound("ui_scroll")
        elif key == pygame.K_DOWN:
            self.option_selected = (self.option_selected + 1) % len(self.options)
            play_sound("ui_scroll")
        elif key == pygame.K_RIGHT:
            return self.option_selected  # the main loop plays the sound, since it depends on the outcome
 
    def column_x(self) -> int:
        """Left edge of the right-hand column (description / options), pushed right if item names are long."""
        widest = max((font.size(f"{ITEMS[k]['name']}: {v}")[0] for k, v in self.items().items()), default=0)
        return max(300, 50 + widest + 60)
 
    def draw_items(self, show_description: bool = True) -> None:
        """Draws the header, item list, pointer and (optionally) the selected item's description."""
        line_size = font.get_linesize() + 16
        keys = list(self.items().keys())
        values = list(self.items().values())
 
        header = font.render(f"{self.player.name}'s {self.title} | {len(keys)}/{MAX_SLOTS}", False, "white")
        screen.blit(header, (190, 15))
 
        if len(keys) == 0:
            empty_text = font.render(f"{self.title} Empty", False, "white")
            screen.blit(empty_text, (50, 70))
            return
 
        # keeps the pointer on a real item after the last one is removed
        self.item_selected = min(self.item_selected, len(keys) - 1)
 
        for i in range(len(keys)):
            item_text = font.render(f"{ITEMS[keys[i]]['name']}: {values[i]}", False, "white")
            screen.blit(item_text, (50, 70 + line_size * i))
 
        pointer = font.render(">", False, "white")
        screen.blit(pointer, (20, 70 + line_size * self.item_selected))
 
        # the options menu takes over this column, so the description hides while it's open
        if show_description:
            x = self.column_x()
            wrap = screen.get_width() - x - 20
            description_text = font.render(ITEMS[keys[self.item_selected]]["description"], False, "white", None, wrap)
            screen.blit(description_text, (x, 70))
 
    def draw_options(self) -> None:
        """Draws the options menu and its pointer in the right-hand column."""
        line_size = font.get_linesize() + 14
        x = self.column_x()
 
        for i, option in enumerate(self.options):
            option_text = font.render(option, False, "white")
            screen.blit(option_text, (x, 70 + line_size * i))
 
        pointer = font.render(">", False, "white")
        screen.blit(pointer, (x - 30, 70 + line_size * self.option_selected))
 
 
 
class NotebookScreen:
    """Read-only list of every recipe the player has baked.
 
    Has the same interface as StorageScreen, so the main loop can treat them alike.
    """
    container = "notebook"
 
    def __init__(self, player, title, scene):
        self.player = player
        self.title = title
        self.scene = scene
        self.item_selected = 0
        self.option_selected = 0  # never used, but reset_chosen() touches every screen
        self.scroll = 0  # index of the first recipe on screen
 
    def recipes(self) -> list[str]:
        return sorted(self.player.notebook)
 
    def visible_rows(self) -> int:
        """How many recipes fit above the bottom-of-screen menus."""
        line = font.get_linesize()
        limit = screen.get_height() - 10 - line - 3 * (line + 8) - 10
        return max(1, (limit - 70) // (line + 16))
 
    def keep_selection_visible(self) -> None:
        rows = self.visible_rows()
        if self.item_selected < self.scroll:
            self.scroll = self.item_selected
        elif self.item_selected >= self.scroll + rows:
            self.scroll = self.item_selected - rows + 1
 
    def handle_item_key(self, key: int) -> None:
        """Scrolls through the recipes. Never selects anything: the notebook is view-only."""
        names = self.recipes()
        if names:
            if key == pygame.K_UP:
                self.item_selected = (self.item_selected - 1) % len(names)
                play_sound("ui_scroll")
            elif key == pygame.K_DOWN:
                self.item_selected = (self.item_selected + 1) % len(names)
                play_sound("ui_scroll")
            self.keep_selection_visible()
        return None
 
    def draw_items(self, show_description: bool = True) -> None:
        """Draws the header, the visible slice of recipes, the pointer and scroll arrows."""
        names = self.recipes()
        plural = "" if len(names) == 1 else "s"
        header = font.render(f"{self.player.name}'s {self.title} | {len(names)} recipe{plural}", False, "white")
        screen.blit(header, (190, 15))
 
        if not names:
            empty_text = font.render(f"{self.title} Empty", False, "white")
            screen.blit(empty_text, (50, 70))
            return
 
        self.item_selected = min(self.item_selected, len(names) - 1)
        self.keep_selection_visible()
 
        rows = self.visible_rows()
        line_size = font.get_linesize() + 16
        max_width = screen.get_width() - 70
 
        for row, name in enumerate(names[self.scroll:self.scroll + rows]):
            screen.blit(font.render(fit_text(name.title(), max_width), False, "white"), (50, 70 + line_size * row))
 
        pointer = font.render(">", False, "white")
        screen.blit(pointer, (20, 70 + line_size * (self.item_selected - self.scroll)))
 
        if self.scroll > 0:  # more recipes above
            screen.blit(font.render("^", False, "white"), (20, 15))
        if self.scroll + rows < len(names):  # more recipes below
            screen.blit(font.render("v", False, "white"), (20, 70 + line_size * rows))
 
 
class IntroScreen:
    """Types out one segment of the intro at a time. Right skips the typing, then moves on."""
    def __init__(self, segments: list[str]):
        self.segments = segments
        self.index = 0
        self.started = None  # set on the first frame a segment is shown
        self.skipped = False
        self.cached_lines = None
 
    def lines(self) -> list[str]:
        # wrapped up front so words don't jump lines while they're being typed
        if self.cached_lines is None:
            self.cached_lines = wrap_text(self.segments[self.index], screen.get_width() - 80)
        return self.cached_lines
 
    def chars_shown(self) -> int:
        if self.started is None:
            self.started = pygame.time.get_ticks()
        if self.skipped:
            return sum(len(line) for line in self.lines())
        return (pygame.time.get_ticks() - self.started) // CHAR_DELAY_MS
 
    def finished_typing(self) -> bool:
        return self.chars_shown() >= sum(len(line) for line in self.lines())
 
    def handle_key(self, key: int) -> bool:
        """Returns True once Right is pressed after the last segment."""
        if key != pygame.K_RIGHT:
            return False
        play_sound("ui_advance")
        if not self.finished_typing():
            self.skipped = True  # show the rest of this segment right away
            return False
        if self.index < len(self.segments) - 1:
            self.index += 1
            self.started = None
            self.skipped = False
            self.cached_lines = None
            return False
        return True
 
    def draw(self) -> None:
        remaining = self.chars_shown()
        line_size = font.get_linesize() + 12
        y = 40
        for line in self.lines():
            if remaining <= 0:
                break
            screen.blit(font.render(line[:remaining], False, "white"), (40, y))
            remaining -= len(line)
            y += line_size
 
        if self.finished_typing():
            text = "Press Right to begin" if self.index == len(self.segments) - 1 else "Press Right to continue"
            prompt = font.render(text, False, "white")
            screen.blit(prompt, (screen.get_width() - prompt.get_width() - 20, screen.get_height() - font.get_linesize() - 10))
 
 
class ForageHaul:
    """Foraged items that didn't fit in the satchel, waiting for the player to keep or toss them."""
    OPTIONS = ["Keep", "Toss", "Back"]
 
    def __init__(self):
        self.items = {}
        self.item_selected = 0
        self.option_selected = 0
        self.choosing = False  # True while the Keep/Toss menu is open
 
    def active(self) -> bool:
        return bool(self.items)
 
    def handle_key(self, key: int, player) -> str | None:
        """Moves through the haul and its menu. Returns a message when something was kept or tossed."""
        names = list(self.items)
 
        if not self.choosing:
            if key == pygame.K_UP:
                self.item_selected = (self.item_selected - 1) % len(names)
                play_sound("ui_scroll")
            elif key == pygame.K_DOWN:
                self.item_selected = (self.item_selected + 1) % len(names)
                play_sound("ui_scroll")
            elif key == pygame.K_RIGHT:
                self.choosing = True
                self.option_selected = 0
                play_sound("ui_advance")
            return None
 
        if key == pygame.K_UP:
            self.option_selected = (self.option_selected - 1) % len(self.OPTIONS)
            play_sound("ui_scroll")
        elif key == pygame.K_DOWN:
            self.option_selected = (self.option_selected + 1) % len(self.OPTIONS)
            play_sound("ui_scroll")
        elif key == pygame.K_RIGHT:
            label = self.OPTIONS[self.option_selected]
            name = names[self.item_selected]
            qty = self.items[name]
            display = ITEMS[name]["name"]
            self.choosing = False
 
            if label == "Keep":
                kept = add_what_fits(player, name, qty)
                if kept == qty:
                    del self.items[name]
                    result = f"Kept {display} x{kept}."
                elif kept > 0:
                    self.items[name] = qty - kept
                    result = f"Kept {kept}, but there's no room for {qty - kept} more {display}."
                else:
                    play_sound("invalid")
                    return f"No room for {display}. Press 1 to open your satchel and drop something, or toss it."
            elif label == "Toss":
                del self.items[name]
                result = f"Tossed {display} x{qty}."
            else:  # Back
                play_sound("ui_advance")
                return None
 
            play_sound("ui_advance")
            self.item_selected = min(self.item_selected, max(len(self.items) - 1, 0))
            return result
        return None
 
    def draw(self) -> None:
        line_size = font.get_linesize() + 16
        header = font.render("Satchel full! Keep or toss:", False, "white")
        screen.blit(header, (190, 15))
 
        names = list(self.items)
        widest = 0
        for i, name in enumerate(names):
            text = font.render(f"{ITEMS[name]['name']}: {self.items[name]}", False, "white")
            widest = max(widest, text.get_width())
            screen.blit(text, (50, 70 + line_size * i))
        screen.blit(font.render(">", False, "white"), (20, 70 + line_size * self.item_selected))
 
        if self.choosing:
            x = max(300, 50 + widest + 60)
            for i, option in enumerate(self.OPTIONS):
                screen.blit(font.render(option, False, "white"), (x, 70 + (line_size + 2) * i))
            screen.blit(font.render(">", False, "white"), (x - 30, 70 + (line_size + 2) * self.option_selected))
 
 
class Character:
    def __init__(self, name: str, energy: int):
        self.name = name
        self.energy = energy
        self.inventory = {}
        self.cabinet = {}
        self.refrigerator = {}
        self.bowl = {}
        self.notebook = set()
 
    def __str__(self):
        return f"Name: {self.name} | Energy: {self.energy}\n{self.inventory}"
 
    def edit_inventory(self, items_with_quantity: tuple[str, int] | list[tuple[str, int]], destination="inventory") -> bool:
        """Adds or subtracts items. Returns False and changes nothing if invalid.
 
        Args:
            self: the object which you're applying the change to.
            destination (str): "inventory", "cabinet", "refrigerator" or "bowl".
            items_with_quantity (tuple[str, int] | list[tuple[str, int]]): a tuple value or a list of tuple values structured with the item as a string in index 0 and the amount of that item in index 1 as an integer.
 
        Returns:
            bool: True if items are successfully added else returns False.
        """
        if destination == "inventory":
            location = self.inventory
        elif destination == "cabinet":
            location = self.cabinet
        elif destination == "refrigerator":
            location = self.refrigerator
        elif destination == "bowl":
            location = self.bowl
        else:
            raise ValueError("Invalid Container, must be inventory, cabinet, refrigerator, or bowl. Check for spelling errors.")
 
        if isinstance(items_with_quantity, tuple):  # If a single tuple is provided, convert it to a list
            items_with_quantity = [items_with_quantity]
 
        totals = dict(location)  # work on a copy
 
        for item, quantity in items_with_quantity:
            totals[item] = totals.get(item, 0) + quantity
 
        # remove items that are now at 0
        totals = {item: qty for item, qty in totals.items() if qty != 0}
 
        if (any(item not in ITEMS for item, _ in items_with_quantity) or
                len(totals) > MAX_SLOTS or
                any(qty < 0 or qty > MAX_STACK for qty in totals.values())):
            return False
 
        location.clear()
        location.update(totals)
        return True
 
 
class Scene:
    """The one place the current scene lives. Everything else asks this object."""
 
    VALID_SCENES = ("kitchen", "forage", "bake", "title", "intro")
 
    # each scene's own menu (bake has none: its screen is the inventory)
    MENUS = {"kitchen": ["Go Forage", "Bake"],
             "forage": ["Check the Forest", "Check the Orchard", "Check the Farm", "Return to Kitchen"],
             "title": ["Play", "Quit"]}
 
    # which key opens which screen, per scene
    SCREEN_KEYS = {"kitchen": {pygame.K_1: "inventory", pygame.K_2: "cabinet", pygame.K_3: "refrigerator", pygame.K_4: "notebook"},
                   "forage": {pygame.K_1: "inventory"},
                   "bake": {pygame.K_1: "inventory", pygame.K_2: "cabinet", pygame.K_3: "refrigerator", pygame.K_4: "notebook"}}
 
    # can the player close the screen they have open?
    CLOSABLE = {"kitchen": True, "forage": True, "bake": False, "title": True, "intro": True}
 
    # menu label -> the scene it leads to
    GOES_TO = {"Go Forage": "forage",
               "Bake": "bake",
               "Return to Kitchen": "kitchen",
               "Play": "intro"}
 
    def __init__(self, name: str):
        self.option_selected = 0
        self.change_to(name)
 
    def change_to(self, new_name: str) -> None:
        """Switch Scenes"""
        if new_name not in self.VALID_SCENES:
            raise ValueError(f"Invalid scene: {new_name!r}, must be one of: {self.VALID_SCENES}!")
        self.name = new_name
        self.option_selected = 0
 
    @property
    def options(self) -> list[str]:
        """The current scene's menu"""
        return self.MENUS.get(self.name, [])
 
    @property
    def closable(self) -> bool:
        return self.CLOSABLE[self.name]
 
    def screen_for(self, key: int) -> str | None:
        """Which storage screen (if any) this key opens in the current scene."""
        return self.SCREEN_KEYS.get(self.name, {}).get(key)
 
    def handle_key(self, key: int) -> str | None:
        """Moves through the scene's menu. Returns the label when Right is pressed."""
        menu = self.options
        if not menu:
            return None
 
        if key == pygame.K_UP:
            self.option_selected = (self.option_selected - 1) % len(menu)
            play_sound("ui_scroll")
        elif key == pygame.K_DOWN:
            self.option_selected = (self.option_selected + 1) % len(menu)
            play_sound("ui_scroll")
        elif key == pygame.K_RIGHT:
            play_sound("ui_advance")
            return menu[self.option_selected]
 
    def draw_scene(self) -> None:
        """Draws and displays the options corresponding to the current scene"""
        centered = self.name == "title"  # the title screen centers its menu under the title
        top = 120
 
        if centered:
            title = title_font.render("The Wandering Baker", False, "white")
            # centered on the line between the top and middle thirds of the screen
            title_y = screen.get_height() // 3 - title.get_height() // 2
            screen.blit(title, ((screen.get_width() - title.get_width()) // 2, title_y))
            top = title_y + title.get_height() + 30
        elif self.name == "kitchen":
            header = title_font.render("Kitchen", False, "white")
            screen.blit(header, ((screen.get_width() - header.get_width()) // 2, 15))
 
        menu = self.options
        if not menu:
            return
 
        line_size = font.get_linesize() + 24
        xs = []
 
        for i, label in enumerate(menu):
            option = font.render(label, False, "white")
            x = (screen.get_width() - option.get_width()) // 2 if centered else 40
            xs.append(x)
            screen.blit(option, (x, top + line_size * i))
 
        pointer = font.render(">", False, "white")
        screen.blit(pointer, (xs[self.option_selected] - 25, top + line_size * self.option_selected))
 
 
class Recipe:
 
    def __init__(self, ingredients: dict):
        self.ingredients = dict(ingredients)
        self.name = self.get_name()
        self.description = self.get_desc()
 
    def __str__(self):
        return self.name or "Unknown"
    
    def get_name(self):
        """Creates a name for the recipe based on the given combination of ingredients"""
        if "crabapple" in self.ingredients and "honey" not in self.ingredients:
            return False
 
        foundational_vals = {item: qty for item, qty in self.ingredients.items()
            if ITEMS[item]["type"] == "foundation"}
        
        flavor_vals = {item: qty for item, qty in self.ingredients.items()
            if ITEMS[item]["type"] != "foundation"}
 
        flavor_val_flavors = []
        for item in flavor_vals:
            flavor_val_flavors.append(ITEMS[item]["type"])
 
        if "sweet" in flavor_val_flavors and "savory" in flavor_val_flavors:
            return False
 
        for name, recipe in BAKED_ITEMS.items():
            if foundational_vals == recipe:
                flavors = " ".join(sorted(flavor_vals))  # sorted so the same mix always gets the same name
                return f"{flavors} {name}".strip().title()
 
        return None  # no match
 
    def get_desc(self):
        pass
#endregion
 
 
 
def reset_chosen():
    """Closes the options menu and puts every menu pointer back on the first option."""
    global chosen_item
    chosen_item = None
    for ui in screens.values():
        ui.option_selected = 0
 
 
def load_sounds() -> dict:
    """Loads every .wav in the SFX folder next to this file, keyed by file name without the extension."""
    sfx_dir = Path(__file__).parent / "SFX"
    return {path.stem: pygame.mixer.Sound(path) for path in sfx_dir.glob("*.wav")}
 
 
def play_sound(name: str) -> None:
    """Plays a loaded sound effect. Does nothing if it isn't loaded, so the game can run silently."""
    sound = SOUNDS.get(name)
    if sound is not None:
        sound.play()
 
 
def fit_text(text: str, max_width: int) -> str:
    """Shortens text with "..." so it renders no wider than max_width pixels."""
    if font.size(text)[0] <= max_width:
        return text
    while text and font.size(text + "...")[0] > max_width:
        text = text[:-1]
    return text + "..."
 
 
def wrap_text(text: str, max_width: int) -> list[str]:
    """Splits text into lines that each render no wider than max_width pixels."""
    lines = []
    line = ""
    for word in text.split():
        attempt = f"{line} {word}".strip()
        if line and font.size(attempt)[0] > max_width:
            lines.append(line)
            line = word
        else:
            line = attempt
    if line:
        lines.append(line)
    return lines
 
 
def add_what_fits(player, item: str, quantity: int, destination: str = "inventory") -> int:
    """Adds as many of an item to a container (the satchel by default) as will fit. Returns how many went in."""
    for amount in range(quantity, 0, -1):
        if player.edit_inventory((item, amount), destination):
            return amount
    return 0
 
 
def collect_forage(player, haul, found: list[tuple[str, int]]) -> str:
    """Adds foraged items to the satchel, sends leftovers to the haul, and returns a message."""
    if not found:
        return "You didn't find anything."
 
    added = []
    for item, qty in found:
        kept = add_what_fits(player, item, qty)
        if kept:
            added.append(f"{ITEMS[item]['name']} x{kept}")
        if kept < qty:
            haul.items[item] = haul.items.get(item, 0) + qty - kept
 
    haul.item_selected = 0
    haul.choosing = False
 
    parts = []
    if added:
        parts.append("Added to your satchel: " + ", ".join(added) + ".")
    if haul.items:
        parts.append("No room for the rest! Choose what to keep or toss.")
    return " ".join(parts)
 
 
def draw_message(message: str, scene) -> None:
    """Draws a message in the bottom-left, leaving room for the hotkey menu."""
    if not message:
        return
    left_width = screen.get_width() - 40
    menu_lines = screen_menu_lines(scene)
    if menu_lines:
        left_width -= max(font.size(text)[0] for text in menu_lines) + 15
    surface = font.render(message, False, "white", None, left_width)
    screen.blit(surface, (20, screen.get_height() - 10 - surface.get_height()))
 
 
def make_options(container: str, scene_name: str, item: str | None = None, quantity: int = 0) -> list[str]:
    """Builds the options menu for one container in one scene."""
    # Doesn't include Move to {current container}
    moves = [label for label, dest in MOVES.items() if dest != container]
 
    if scene_name == "bake":
        # acorns can be ground into flour, but only from the satchel and only with 3 or more
        grind = ["Grind"] if container == "inventory" and item == "acorn" and quantity >= 3 else []
        return ["Add to Bowl"] + grind + moves + ["Trash", "Back"]
 
    if scene_name == "forage":
        moves = [label for label in moves if label == "Move to Inventory"]
        first = ["Drop"] if container == "inventory" else []
        return first + moves + ["Back"]
 
    # kitchen
    first = ["Trash"] if container == "inventory" else []
    return first + moves + ["Back"]
 
 
def stir_bowl(player) -> str:
    """Tries to bake whatever is in the bowl. Returns a message to show the player."""
    FAILED_RECIPE_STATEMENTS = ["That wouldn't make anything good.", 
                                "This might make your professor cry.", 
                                "Nope.",
                                "Didn't you go to culinary school??",
                                "Yuck."]
    
    if not player.bowl:
        play_sound("invalid")
        return "The bowl is empty."
 
    recipe = Recipe(player.bowl)
    if not recipe.name:  # get_name returns None for no match and False for a bad mix
        play_sound("invalid")
        return f"{FAILED_RECIPE_STATEMENTS[randint(0, len(FAILED_RECIPE_STATEMENTS) - 1)]} Empty the bowl and try a different combination."
 
    is_new = recipe.name not in player.notebook
    player.notebook.add(recipe.name)
    player.bowl.clear()
    play_sound("recipe_success")
    return f"You baked: {recipe.name}!" + (" New recipe!" if is_new else "")
 
 
def screen_menu_lines(scene) -> list[str]:
    """One "key: Name" line for each storage screen the current scene lets the player open."""
    return [f"{pygame.key.name(key)}: {screens[name].title}"
            for key, name in Scene.SCREEN_KEYS.get(scene.name, {}).items()]
 
 
def draw_screen_menu(scene) -> None:
    """Draws the always-visible list of screen hotkeys in the bottom-right corner."""
    lines = screen_menu_lines(scene)
    step = font.get_linesize() + 8
 
    for i, text in enumerate(reversed(lines)):  # bottom-up so the list ends at the corner
        surface = font.render(text, False, "white")
        x = screen.get_width() - surface.get_width() - 15
        y = screen.get_height() - 10 - font.get_linesize() - step * i
        screen.blit(surface, (x, y))
 
 
def draw_bake_info(player, message: str, scene) -> None:
    """Draws the bowl contents, key hints and last message in the bottom-left of the bake screen."""
    # leave room on the right for the screen hotkey menu
    left_width = screen.get_width() - 40
    menu_lines = screen_menu_lines(scene)
    if menu_lines:
        left_width -= max(font.size(text)[0] for text in menu_lines) + 15
 
    contents = ", ".join(f"{ITEMS[item]['name']} x{qty}" for item, qty in player.bowl.items()) or "empty"
 
    y = screen.get_height() - 10
    # stacked bottom-up: hint, then bowl, then the last message
    for text in ("S: Stir    E: Empty Bowl    Esc: Back", f"Bowl: {contents}", message):
        if not text:
            continue
        surface = font.render(text, False, "white", None, left_width)
        y -= surface.get_height()
        screen.blit(surface, (20, y))
        y -= 12
 
 
def location_rng(location_choice: int) -> list[tuple[str, int]]:
    """Randomizes results of foraging based on location foraged and item rarity"""
    repetition = randint(1, 3)
    new_items = {}
 
    if location_choice == 0: # Forest
        for item in LOCATION_ITEMS["forest"]:
            new_items[item] = 0
 
    elif location_choice == 1: # Orchard
        for item in LOCATION_ITEMS["orchard"]:
            new_items[item] = 0
 
    elif location_choice == 2: # Farm
        for item in LOCATION_ITEMS["farm"]:
            new_items[item] = 0
 
    for _ in range(repetition):
        random_coefficent = randint(1, 4)
        for i, item in enumerate(new_items):
            if item[1] <= random_coefficent:
                if item[1] < 2:
                    new_items[item] += randint(2, 3)
                elif item[1] == 2:
                    new_items[item] += randint(1, 3)
                elif item[1] == 3:
                    new_items[item] += randint(1, 2)
                elif item[1] == 4:
                    new_items[item] += randint(0, 1)
 
    final_values = []
    final_keys = []
 
    for val in list(new_items.values()):
        final_values.append(val)
 
    for key in new_items:
        final_keys.append(key[0])
 
    result = [(k, v) for k, v in zip(final_keys, final_values)] # formatted for edit_inventory yay!
    result = [pair for pair in result if pair[1] != 0] # removes items with 0 quantity
 
    return result
 
if __name__ == "__main__":
 
    pygame.init()
    screen = pygame.display.set_mode((800, 600))
    clock = pygame.time.Clock()
 
    try:
        SOUNDS.update(load_sounds())
    except pygame.error:
        pass  # no audio device or unreadable file, so the game just runs silently
 
    font_path = Path(__file__).parent / "fonts" / "Jersey10-Regular.ttf"
    font = pygame.font.Font(font_path, 32)
    title_font = pygame.font.Font(font_path, 52)
 
    running = True
    chosen_item = None
    message = ""  # feedback shown on the bake screen
 
    player = Character("Saffron", 6)
 
    scene = Scene("title")  # the game starts here and never comes back
 
    inventory_ui = StorageScreen(player, "inventory", "Satchel", scene)
    cabinet_ui = StorageScreen(player, "cabinet", "Cabinet", scene)
    refrigerator_ui = StorageScreen(player, "refrigerator", "Fridge", scene)
    notebook_ui = NotebookScreen(player, "Notebook", scene)
    screens = {"inventory": inventory_ui, "cabinet": cabinet_ui, "refrigerator": refrigerator_ui,
               "notebook": notebook_ui}
    intro = IntroScreen(INTRO_SEGMENTS)
    haul = ForageHaul()
 
    # a scene where the screen can't be closed always starts with the inventory showing
    current_screen = None if scene.closable else inventory_ui
 
    while running:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
 
            elif event.type == pygame.KEYDOWN:
                # Esc or Left goes back one step
                if event.key in (pygame.K_ESCAPE, pygame.K_LEFT):
                    if chosen_item is not None:  # close the options menu
                        reset_chosen()
                        play_sound("ui_advance")
                    elif current_screen is not None and scene.closable:  # close the screen
                        current_screen = None
                        play_sound("ui_advance")
                    elif scene.name == "bake":  # leave baking
                        scene.change_to("kitchen")
                        current_screen = None
                        play_sound("ui_advance")
 
                    continue
 
                # the scene decides which keys open which screens, and whether they can close
                target = scene.screen_for(event.key)
                if target is not None:
                    opened = screens[target]
                    if current_screen is opened and scene.closable:
                        current_screen = None
                    else:
                        current_screen = opened
                    reset_chosen()
                    play_sound("ui_advance")
 
                if scene.name == "bake" and chosen_item is None:
                    if event.key == pygame.K_s:
                        message = stir_bowl(player)
                    elif event.key == pygame.K_e:
                        player.bowl.clear()
                        message = "You emptied the bowl."
 
                if current_screen is not None:
                    if chosen_item is None:
                        chosen_item = current_screen.handle_item_key(event.key)
                    else:
                        choice = current_screen.handle_option_key(event.key)
 
                        if choice is not None:  # only when Right was pressed
                            label = current_screen.options[choice]
                            source = current_screen.container
                            sound = "ui_advance"  # swapped below if the action fails or deserves its own sound
 
                            if label in ("Drop", "Trash"):
                                # throw away the whole stack
                                player.edit_inventory((chosen_item, -current_screen.items()[chosen_item]), source)
 
                            elif label in MOVES:
                                # move the whole stack, or as much of it as the destination can fit
                                amount = current_screen.items()[chosen_item]
                                moved = add_what_fits(player, chosen_item, amount, MOVES[label])
                                if moved:
                                    player.edit_inventory((chosen_item, -moved), source)
                                else:
                                    sound = "invalid"
 
                            elif label == "Add to Bowl":
                                if player.edit_inventory((chosen_item, 1), "bowl"):
                                    player.edit_inventory((chosen_item, -1), source)
                                    message = ""
                                    sound = "bowl_add"
                                else:
                                    sound = "invalid"
 
                            elif label == "Grind":
                                # take the acorns out first so a full satchel can still fit the flour
                                if player.edit_inventory((chosen_item, -3), source):
                                    if player.edit_inventory(("acorn_flour", 1), source):
                                        message = ""  # no message on success, just clears any old one
                                    else:
                                        player.edit_inventory((chosen_item, 3), source)  # undo
                                        message = "No room for the acorn flour."
                                        sound = "invalid"
 
                            # every choice closes the menu
                            play_sound(sound)
                            reset_chosen()
                elif haul.active():
                    # foraged items are waiting to be kept or tossed
                    result = haul.handle_key(event.key, player)
                    if result:
                        message = result
 
                elif scene.name == "intro":
                    if intro.handle_key(event.key):  # last segment finished
                        scene.change_to("kitchen")
                        current_screen = None if scene.closable else inventory_ui
                        reset_chosen()
 
                else:
                    # no storage screen open, so the key belongs to the scene's own menu
                    label = scene.handle_key(event.key)
 
                    if label in Scene.GOES_TO:
                        scene.change_to(Scene.GOES_TO[label])
                        message = ""
                        current_screen = None if scene.closable else inventory_ui
                        reset_chosen()
 
                    elif label in FORAGE_SPOTS:
                        items_gathered = location_rng(FORAGE_SPOTS[label])
                        message = collect_forage(player, haul, items_gathered)
 
                    elif label == "Quit":
                        running = False
 
        screen.fill((51, 47, 69))  # wipe the last frame
 
        if current_screen is not None:
            current_screen.draw_items(show_description=chosen_item is None)
            if chosen_item is not None:
                current_screen.draw_options()
            if scene.name == "bake":
                draw_bake_info(player, message, scene)
        elif haul.active():
            haul.draw()
            draw_message(message, scene)
        elif scene.name == "intro":
            intro.draw()
        else:
            scene.draw_scene()
            if scene.name == "forage":
                draw_message(message, scene)
 
        draw_screen_menu(scene)  # always visible, shows only what this scene allows
 
        pygame.display.flip()  # show the new frame
        clock.tick(60)
 
    pygame.quit()
 
