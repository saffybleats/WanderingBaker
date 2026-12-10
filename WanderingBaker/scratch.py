from game_logic import (LOCATION_ITEMS, BAKED_ITEMS, ITEMS)
from random import randint

def location_rng(location_choice: int):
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

    result = [(k, v) for k, v in zip(final_keys, final_values)] # formatted for edit inventory!
    result = [pair for pair in result if pair[1] != 0] # removes items with 0 quantity
    
    return result


class Recipe:
    def __init__(self, ingredients: dict):
        self.ingredients = ingredients
        self.name = self.get_name()
        self.description = self.get_desc()

    def get_name(self):
        """Creates a name for the recipe based on the given combination of ingredients"""
        foundational_vals = {item: qty for item, qty in self.ingredients.items()
            if ITEMS[item]["type"] == "foundation"}
        
        flavor_vals = {item: qty for item, qty in self.ingredients.items()
            if ITEMS[item]["type"] == "flavor"}

        flavors = ""

        for name, self.ingredients in BAKED_ITEMS.items():
            if foundational_vals == self.ingredients:
                for val in flavor_vals:
                    flavors += f"{val} "
                return flavors + name
                    
        return None  # no match

    def get_desc(self):
        pass




dessert_1 = {"acorn_flour": 1, "egg": 2, "butter": 2, "honey": 1, "raspberry": 3, "olive": 4}

new_desert = Recipe(dessert_1)

print(new_desert.name)



