# requires highspy module. On windows, install via 'pip install highspy==1.9'
import json
from collections import defaultdict
from dataclasses import dataclass, field
import traceback
from typing import Dict, List, Optional

BUFF_PATH = "buffs.json"
PROJECT_PATH = "projects.json"
ITEM_PATH = "items.json"
CHAR_PATH = "chars.json"

CFG_NAME = "config_max"
with open(f"{CFG_NAME}.json", encoding="utf-8") as f:
    cfg = json.load(f)

WORK_PER_SECOND = 10
WORK_PER_DAY = 24*3600*WORK_PER_SECOND
HOUR = 3600 * WORK_PER_SECOND

DEDUCT_COST = not cfg.get("ignore cost", False)

downtime_hours = 10

RESEARCH_BUFFS = {
    "ranch_chicken": [2,5,8,11,15],
    "ranch_pig": [2,5,10],
    "ranch_cow": [2,5,10],
    "ranch_sheep": [2,5,10],
    "mine": [5],
    "forest": [5],
}

res_default = {
    "More Chickens": 0,
    "More Pigs": 0,
    "More Cows": 0,
    "More Sheep": 0,
    "Advanced Mining": 0,
    "Advanced Logging": 0,
}

TRB = ("mine", "forest")

RESEARCH = res_default | cfg.get("research", {})
RESEARCH_KEYS = dict(zip(res_default, RESEARCH_BUFFS))
RESEARCH = {RESEARCH_KEYS[k]: v for k, v in RESEARCH.items()}

COLLECTION_PTS = cfg.get("collection", 0)
COLLECTION_BUFFS = {
    100: ("farm", 4),
    350: ("orchard", 4),
    600: ("nursery", 4),
    850: ("farm", 8),
    1200: ("orchard", 8),
    1700: ("nursery", 8),
}

BUFFS = {}
for k,v in RESEARCH.items():
    if v > 0 and k in TRB:
        BUFFS[k] = RESEARCH_BUFFS[k][v-1]
for k,v in COLLECTION_BUFFS.items():
    if k <= COLLECTION_PTS:
        place, amt = v
        if place not in BUFFS:
            BUFFS[place] = amt
        else:
            BUFFS[place] += amt

def clamp(a:float, b:float, c:float) -> float:
    return b if a < b else c if a > c else a

@dataclass
class Place:
    name: str
    id: int = 0
    manual_slots: int = 0
    auto_slots: int = 0
    auto_slot_penalty: int = 0   # number of manual slots blocked per auto slot
    char_only: bool = False
    once_per_day: bool = False   # special "found" rule
    
PLACES = {
    # Allow both manual & auto
    "farm": Place("farm", 101, manual_slots=cfg["slots"]["farm"][0], auto_slots=cfg["slots"]["farm"][1], auto_slot_penalty=9),
    "orchard": Place("orchard", 501, manual_slots=cfg["slots"]["orchard"][0], auto_slots=cfg["slots"]["orchard"][1], auto_slot_penalty=4),
    "nursery": Place("nursery", 502, manual_slots=cfg["slots"]["nursery"][0], auto_slots=cfg["slots"]["nursery"][1], auto_slot_penalty=3),

    # Manual only
    "found": Place("found", manual_slots=2, char_only=False, once_per_day=True),
    "found_honey": Place("found_honey", manual_slots=4, char_only=False, once_per_day=True),

    "shop": Place("shop"),

    # Character only
    "Café Manjuu": Place("Café Manjuu", 901, auto_slots=cfg["slots"]["Café Manjuu"], char_only=True),
    "ranch_chicken": Place("ranch_chicken", 102, auto_slots=1, char_only=True),
    "ranch_pig": Place("ranch_pig", 102, auto_slots=1, char_only=True),
    "ranch_cow": Place("ranch_cow", 102, auto_slots=1, char_only=True),
    "ranch_sheep": Place("ranch_sheep", 102, auto_slots=1, char_only=True),
    "mine": Place("mine", 401, auto_slots=cfg["slots"]["mine"], char_only=True),
    "forest": Place("forest", 402, auto_slots=cfg["slots"]["forest"], char_only=True),
    "Golden Koi Restaurant": Place("Golden Koi Restaurant", 601, auto_slots=cfg["slots"]["Golden Koi Restaurant"], char_only=True),
    "Polar Bear Teahouse": Place("Polar Bear Teahouse", 602, auto_slots=cfg["slots"]["Polar Bear Teahouse"], char_only=True),
    "Manjuu Eatery": Place("Manjuu Eatery", 603, auto_slots=cfg["slots"]["Manjuu Eatery"], char_only=True),
    "Fin-'n'-Feather Grill": Place("Fin-'n'-Feather Grill", 604, auto_slots=cfg["slots"]["Fin-'n'-Feather Grill"], char_only=True),
    "Lumber Processing": Place("Lumber Processing", 703, auto_slots=cfg["slots"]["Lumber Processing"], char_only=True),
    "Machinery Production": Place("Machinery Production", 704, auto_slots=cfg["slots"]["Machinery Production"], char_only=True),
    "Arts & Crafts": Place("Arts & Crafts", 706, auto_slots=cfg["slots"]["Arts & Crafts"], char_only=True),
    "Electronic Production": Place("Electronic Production", 705, auto_slots=cfg["slots"]["Electronic Production"], char_only=True),
}

project_extension = {
    "Wheat Seeds": {"id": 1000, "inputs": {"Development Funds": 20}, "outputs": {"Wheat Seeds": 1}, "place": "shop"},
    "Corn Seeds": {"id": 1001, "inputs": {"Development Funds": 40}, "outputs": {"Corn Seeds": 1}, "place": "shop"},
    "Rice Seeds": {"id": 1002, "inputs": {"Development Funds": 40}, "outputs": {"Upland Rice Seeds": 1}, "place": "shop"},
    "Napa Cabbage Seeds": {"id": 1003, "inputs": {"Development Funds": 60}, "outputs": {"Napa Cabbage Seeds": 1}, "place": "shop"},
    "Carrot Seeds": {"id": 1004, "inputs": {"Development Funds": 100}, "outputs": {"Carrot Seeds": 1}, "place": "shop"},
    "Potato Seeds": {"id": 1005, "inputs": {"Development Funds": 20}, "outputs": {"Potato Seeds": 1}, "place": "shop"},
    "Soy Bean Seeds": {"id": 1006, "inputs": {"Development Funds": 60}, "outputs": {"Soy Bean Seeds": 1}, "place": "shop"},
    "Onion Seeds": {"id": 1007, "inputs": {"Development Funds": 120}, "outputs": {"Onion Seeds": 1}, "place": "shop"},
    "Grass Seeds": {"id": 1008, "inputs": {"Development Funds": 20}, "outputs": {"Grass Seeds": 1}, "place": "shop"},
    "Coffee Tree Seeds": {"id": 1009, "inputs": {"Development Funds": 120}, "outputs": {"Coffee Tree Seeds": 1}, "place": "shop"},
    "Flax Seeds": {"id": 1010, "inputs": {"Development Funds": 60}, "outputs": {"Flax Seeds": 1}, "place": "shop"},
    "Strawberry Seeds": {"id": 1011, "inputs": {"Development Funds": 120}, "outputs": {"Strawberry Seeds": 1}, "place": "shop"},
    "Cotton Seeds": {"id": 1012, "inputs": {"Development Funds": 80}, "outputs": {"Cotton Seeds": 1}, "place": "shop"},
    "Tea Tree Seeds": {"id": 1014, "inputs": {"Development Funds": 150}, "outputs": {"Tea Tree Seeds": 1}, "place": "shop"},
    "Lavender Seeds": {"id": 1015, "inputs": {"Development Funds": 160}, "outputs": {"Lavender Seeds": 1}, "place": "shop"},
    "Apple Tree Seeds": {"id": 1016, "inputs": {"Development Funds": 100}, "outputs": {"Apple Tree Seeds": 1}, "place": "shop"},
    "Citrus Fruit Tree Seeds": {"id": 1017, "inputs": {"Development Funds": 120}, "outputs": {"Citrus Fruit Tree Seeds": 1}, "place": "shop"},
    "Banana Tree Seeds": {"id": 1018, "inputs": {"Development Funds": 140}, "outputs": {"Banana Tree Seed": 1}, "place": "shop"},
    "Mango Tree Seeds": {"id": 1019, "inputs": {"Development Funds": 180}, "outputs": {"Mango Tree Seeds": 1}, "place": "shop"},
    "Lemon Tree Seeds": {"id": 1020, "inputs": {"Development Funds": 80}, "outputs": {"Lemon Tree Seed": 1}, "place": "shop"},
    "Avocado Tree Seeds": {"id": 1021, "inputs": {"Development Funds": 240}, "outputs": {"Avocade Tree Seeds": 1}, "place": "shop"},
    "Rubber Tree Seeds": {"id": 1022, "inputs": {"Development Funds": 280}, "outputs": {"Rubber Tree Seeds": 1}, "place": "shop"},
    "Yoizuki Pear Seeds": {"id": 4006, "inputs": {"Development Funds": 120}, "outputs": {"Yoizuki Pear Seeds": 1}, "place": "shop"},
    "Kaki Persimmon Seeds": {"id": 4008, "inputs": {"Development Funds": 180}, "outputs": {"Kaki Persimmon Seeds": 1}, "place": "shop"},
    "Find Honey": {"id": 2606, "outputs": {"Fresh Honey": 1}, "place": "found_honey", "time": 24*36000},
    "Find Peanuts": {"id": 4003, "outputs": {"Peanuts": 24}, "place": "found", "time": 24*36000},
    "Find Matsutake": {"id": 4004, "outputs": {"Matsutake": 6}, "place": "found", "time": 24*36000},
    "Find Autumn Chrysanthemum": {"id": 4001, "outputs": {"Autumn Chrysanthemum": 8}, "place": "found", "time": 24*36000},
    "Find Reed Bed": {"id": 4002, "outputs": {"Reed Flowers": 16}, "place": "found", "time": 24*36000},
    "Clucky Clucky Bird Feed": {"id": 1234, "inputs": {"Wheat": 30}, "outputs": {"Clucky Clucky Bird Feed": 10}, "place": "shop"},
    "Oinky Oinky Pig Feed": {"id": 1235, "inputs": {"Corn": 30}, "outputs": {"Oinky Oinky Pig Feed": 10}, "place": "shop"},
    "Moo Moo Cow Feed": {"id": 1236, "inputs": {"Grass": 30}, "outputs": {"Moo Moo Cow Feed": 10}, "place": "shop"},
    "Baa Baa Sheep Feed": {"id": 1237, "inputs": {"Grass": 30}, "outputs": {"Baa Baa Sheep Feed": 10}, "place": "shop"},
    "Flour": {"id": 10234, "inputs": {"Wheat": 6}, "outputs": {"Flour": 1}, "place": "shop"},
}

FOUND_ITEMS = cfg.get("extra daily", {
    "Fresh Honey": 4,
    "Peanuts": 24,
    "Matsutake": 6,
    "Autumn Chrysanthemum": 8,
    "Reed Flowers": 16,
})

ENERGY_DRINKS = cfg.get("daily drinks", 0)

item_to_place = {
  "Coal": "mine",
  "Copper Ore": "mine",
  "Bauxite Ore": "mine",
  "Iron Ore": "mine",
  "Sulfur": "mine",
  "Silver Ore": "mine",
  "Raw Timber": "forest",
  "Workable Wood": "forest",
  "Premium Wood": "forest",
  "Elegant Wood": "forest",
  "Wheat Seeds Seeds": "shop",
  "Corn Seeds": "shop",
  "Upland Rice Seeds": "shop",
  "Napa Cabbage Seeds": "shop",
  "Potato Seeds": "shop",
  "Soy Bean Seeds": "shop",
  "Grass Seeds": "shop",
  "Coffee Tree Seeds": "shop",
  "Apple Tree Seeds": "shop",
  "Citrus Fruit Tree Seeds": "shop",
  "Banana Tree Seed": "shop",
  "Mango Seeds": "shop",
  "Lemon Tree Seed": "shop",
  "Avocado Tree Seeds": "shop",
  "Rubber Tree Seeds": "shop",
  "Yoizuki Pear Seeds": "shop",
  "Kaki Persimmon Seeds": "shop",
  "Carrot Seeds": "shop",
  "Onion Seeds": "shop",
  "Flax Seeds": "shop",
  "Strawberry Seeds": "shop",
  "Cotton Seeds": "shop",
  "Tea Tree Seeds": "shop",
  "Lavender Seeds": "shop",
  "Wheat": "farm",
  "Corn": "farm",
  "Rice": "farm",
  "Napa Cabbage": "farm",
  "Potato": "farm",
  "Soy Beans": "farm",
  "Grass": "farm",
  "Coffee Beans": "farm",
  "Apple": "orchard",
  "Citrus Fruit": "orchard",
  "Banana": "orchard",
  "Mango": "orchard",
  "Lemon": "orchard",
  "Avocado": "orchard",
  "Rubber": "orchard",
  "Yoizuki Pear": "orchard",
  "Kaki Persimmon": "orchard",
  "Carrot": "nursery",
  "Onion": "nursery",
  "Flax": "nursery",
  "Strawberries": "nursery",
  "Cotton": "nursery",
  "Tea Leaves": "nursery",
  "Lavender": "nursery",
  "Eggs": "ranch_chicken",
  "Fresh Meat": "ranch_pig",
  "Milk": "ranch_cow",
  "Wool": "ranch_sheep",
  "Flour": "shop",
  "Honey": "found",
  "Matsutake": "found",
  "Autumn Chrysanthemum": "found",
  "Peanuts": "found",
  "Reed Flowers": "found",
  "Tofu": "Golden Koi Restaurant",
  "Tofu with Minced Meat": "Golden Koi Restaurant",
  "Omurice": "Golden Koi Restaurant",
  "Cabbage and Tofu Soup": "Golden Koi Restaurant",
  "Vegetable Salad": "Golden Koi Restaurant",
  "Classic Tofu Combo": "Golden Koi Restaurant",
  "Hearty Meal": "Golden Koi Restaurant",
  "Dried Persimmon": "Golden Koi Restaurant",
  "Matsutake and Chicken Soup": "Golden Koi Restaurant",
  "Apple Juice": "Polar Bear Teahouse",
  "Banana and Mango Juice": "Polar Bear Teahouse",
  "Honey and Lemon Water": "Polar Bear Teahouse",
  "Strawberry Lemon Drink": "Polar Bear Teahouse",
  "Lavender Tea": "Polar Bear Teahouse",
  "Strawberry Honey Frappé": "Polar Bear Teahouse",
  "Floral and Fruity": "Polar Bear Teahouse",
  "Colorful Fruit Paradise": "Polar Bear Teahouse",
  "Sunny Honey": "Polar Bear Teahouse",
  "Carrot and Pear Juice": "Polar Bear Teahouse",
  "Chrysanthemum Tea": "Polar Bear Teahouse",
  "Corn Cup": "Manjuu Eatery",
  "Apple Pie": "Manjuu Eatery",
  "Orange Pie": "Manjuu Eatery",
  "Sticky Rice with Mango": "Manjuu Eatery",
  "Banana Crêpe": "Manjuu Eatery",
  "Strawberry Charlotte": "Manjuu Eatery",
  "Succulently Sweet": "Manjuu Eatery",
  "Orchard Duo": "Manjuu Eatery",
  "Berry and Orange Dessert": "Manjuu Eatery",
  "Coal-Roasted Skewer": "Fin-'n'-Feather Grill",
  "Chicken and Potato Hors d'Oeuvre": "Fin-'n'-Feather Grill",
  "Stir-Fried Chicken": "Fin-'n'-Feather Grill",
  "Rolled Carrot Omelette": "Fin-'n'-Feather Grill",
  "Steak Bowl": "Fin-'n'-Feather Grill",
  "The Carne-val": "Fin-'n'-Feather Grill",
  "Double Energy Combo": "Fin-'n'-Feather Grill",
  "Omelette": "Café Manjuu",
  "Iced Coffee": "Café Manjuu",
  "Cheese": "Café Manjuu",
  "Latte": "Café Manjuu",
  "Citrus Coffee": "Café Manjuu",
  "Strawberry Milkshake": "Café Manjuu",
  "Morning Light Energy Combo": "Café Manjuu",
  "The Wake-Up Call": "Café Manjuu",
  "Fruity & Fruitier": "Café Manjuu",
  "Paper": "Lumber Processing",
  "Notebook": "Lumber Processing",
  "Chair and Desk": "Lumber Processing",
  "Choice Wooden Barrel": "Lumber Processing",
  "Filing Cabinet": "Lumber Processing",
  "Charcoal Brush": "Machinery Production",
  "Nails": "Machinery Production",
  "Cable": "Machinery Production",
  "Chemicals": "Machinery Production",
  "Gunpowder": "Machinery Production",
  "Utensils": "Machinery Production",
  "Cloth": "Arts & Crafts",
  "Leather": "Arts & Crafts",
  "Rope": "Arts & Crafts",
  "Gloves": "Arts & Crafts",
  "Aroma Sachet": "Arts & Crafts",
  "Shoes": "Arts & Crafts",
  "Wound Dressings": "Arts & Crafts",
  "Autumn Bouquet": "Arts & Crafts",
  "Peanut Oil": "Arts & Crafts",
  "Ink Cartridge": "Electronic Production",
  "Clock": "Electronic Production",
  "Battery": "Electronic Production",
  "Water Filter": "Electronic Production",
}

RANKS = {
    "bronze": {"sale_coeff": 0.9, "min": -1, "max": 0, "staff": 1, "slots": 2, "amount": 5},
    "silver": {"sale_coeff": 1, "min": -1, "max": 1, "staff": 1, "slots": 2, "amount": 6},
    "gold": {"sale_coeff": 1.1, "min": -1, "max": 2, "staff": 2, "slots": 3, "amount": 6},
    "diamond": {"sale_coeff": 1.15, "min": -1, "max": 2, "staff": 2, "slots": 4, "amount": 6},
}

SHOPS = cfg["shops"]

seasonal = cfg.get("not sellable", ["Dried Persimmon", "Matsutake and Chicken Soup", "Carrot and Pear Juice", "Chrysanthemum Tea"])

item_to_shop = {meal: shop for shop, data in SHOPS.items() for meal in data["meals"] if meal not in seasonal}

FACTORIES = cfg["factories"]

PRODUCTION = cfg.get("production", [
    "Raw Timber",
    "Workable Wood",
    "Premium Wood",
    "Elegant Wood",
    "Coal",
    "Copper Ore",
    "Bauxite Ore",
    "Iron Ore",
    "Sulfur",
    "Silver Ore",
])

BUFF_TYPES = {
    1: "stat",
    2: "stamina",
    101: "bonus_chance",
    102: "work",
    103: "research",
    601: "sales",
    602: "sale_slot_limit"
}

with open(CHAR_PATH, encoding="utf-8") as f:
    char_data = json.load(f)
char_by_name = {i["name"]: k for k,i in char_data.items() if k.isdigit()}
with open(BUFF_PATH, encoding="utf-8") as f:
    buff_data = json.load(f)
with open(PROJECT_PATH, "r", encoding="utf-8") as f:
    projdata = json.load(f)
with open(ITEM_PATH, "r", encoding="utf-8") as f:
    itemdata = json.load(f)
item_by_name = {i["name"]: k for k,i in itemdata.items() if k.isdigit()}

ATTRS = ["", "Farming", "Gathering", "Husbandry", "Cooking", "Managing", "Manufacturing"]

SEASON_PTS_FACTOR = cfg.get("season pts weight", 1)
MONEY_FACTOR = cfg.get("profit weight", 1)

CHARACTERS = cfg["characters"]

BOOKS = cfg.get("books", {})
ADD_OVERRIDE = cfg.get("use books as override", False)

def get_grade(stat):
    # if stat < 25:
    #     return "E", 0, 0.05
    # if stat < 50:
    #     return "D", 0.02, 0.16
    # if stat < 80:
    #     return "C", 0.05, 0.3
    # if stat < 120:
    #     return "B", 0.1, 0.42
    # if stat < 200:
    #     return "A", 0.15, 0.56
    # if stat < 320:
    #     return "S", 0.2, 0.72
    # if stat < 500:
    #     return "SS", 0.23, 0.84
    # return "SSS", 0.25, 1
    if 25 <= stat <= 49:
        return "D", 0.02, 0.16
    if 50 <= stat <= 79:
        return "C", 0.05, 0.3
    if 80 <= stat <= 119:
        return "B", 0.1, 0.42
    if 120 <= stat <= 199:
        return "A", 0.15, 0.56
    if 200 <= stat <= 319:
        return "S", 0.2, 0.72
    if 320 <= stat <= 499:
        return "SS", 0.23, 0.84
    if 500 <= stat <= 999:
        return "SSS", 0.25, 1
    return "E", 0, 0.05

@dataclass
class Project:
    id: int
    name: str
    inputs: Dict[str, float]
    inputs_man: Dict[str, float]
    outputs: Dict[str, float]
    outputs_man: Dict[str, float]
    time: float       # in minutes
    stamina: float
    place: Place
    attribute: str

    # optional computed fields
    dependencies: List[str] = field(default_factory=list)
    dependents: List[str] = field(default_factory=list)
    cost: Optional[float] = None

class ProjectManager:
    def __init__(self):
        self.projects: Dict[str, Project] = {}
        self.resource_producers: Dict[str, List[str]] = defaultdict(list)
        self.resource_consumers: Dict[str, List[str]] = defaultdict(list)

    def load(self):
        """Load canonical project data from JSON."""
        for id, props in projdata.items():
            if not id.isdigit():
                continue
            if not props.get("commission_product"):
                continue
            name = props.get("name", "")
            if name in self.projects:
                print(id)
                continue
            place = PLACES[item_to_place.get(name, "unknown")]
            r = 1 + RESEARCH.get(place.name, 0) if place.name not in TRB else 1
            inputs = {itemdata[str(i)]["name"]: n * r for i, n in props.get("commission_cost", [])}
            inputs_man = {itemdata[str(i)]["name"]: n * r for i, n in props.get("cost", [])}
            outputs = {itemdata[str(i)]["name"]: n * r for i, n in props.get("commission_product", [])}
            outputs_man = {itemdata[str(i)]["name"]: n * r for i, n in props.get("drop_display", [])}
            if props.get("second_product"):
                sp = props["second_product"]
                spd = props["second_product_display"]
                outputs[itemdata[str(sp[1][1])]["name"]] = spd[0][1] / sp[0] * r
            proj = Project(
                id=id,
                name=name,
                inputs=inputs,
                inputs_man=inputs_man,
                outputs=outputs,
                outputs_man=outputs_man,
                time=props.get("workload", 0),
                stamina=props.get("stamina_cost", 0),
                place=place,
                attribute=ATTRS[props.get("attribute", 0)]
            )
            self.projects[name] = proj
        for name, props in project_extension.items():
            proj = Project(
                id=props["id"],
                name=name,
                inputs=props.get("inputs", {}),
                inputs_man={},
                outputs=props.get("outputs", {}),
                outputs_man=props.get("outputs_man", {}),
                time=props.get("time", 0),
                stamina=0,
                place=PLACES[props["place"]],
                attribute=""
            )
            self.projects[name] = proj

        self._build_dependencies()
        self._build_costs()

    def _build_dependencies(self):
        """Link projects via shared resources."""
        for name, proj in self.projects.items():
            for res in proj.outputs:
                self.resource_producers[res].append(name)
            for res in proj.inputs:
                self.resource_consumers[res].append(name)

        for name, proj in self.projects.items():
            deps = set()
            for res in proj.inputs:
                deps.update(self.resource_producers.get(res, []))
            proj.dependencies = sorted(deps)
            deps = set()
            for res in proj.outputs:
                deps.update(self.resource_consumers.get(res, []))
            proj.dependents = sorted(deps)

    def _build_costs(self):
        """Attribute a cost to every project."""
        queue = [i for i in self.projects]
        while queue:
            new_queue = []
            for name in queue:
                data = self.projects[name]
                if set(data.inputs) == {"Development Funds"}:
                    data.cost = data.inputs["Development Funds"]
                    continue
                inputs = data.inputs_man or data.inputs
                full_cost = 0
                redo = False
                for inp in inputs:
                    cost = float("inf")
                    for d in data.dependencies:
                        dep = self.projects[d]
                        if dep.cost is None:
                            new_queue.append(name)
                            redo = True
                            break
                        if inp in dep.outputs:
                            c = inputs[inp] / dep.outputs[inp] * dep.cost
                            cost = c if c < cost else cost
                    if redo:
                        break
                    full_cost += cost
                data.cost = None if redo else full_cost
            if len(new_queue) == len(queue):
                raise RuntimeError("Cannot determine cost for all projects")
            queue = new_queue



    def optimisable_projects(self):
        """Return only projects that are worth optimizing (auto slots etc.)."""
        excluded_places = {"found", "found_honey"}
        optimisable = {}
        for name, p in self.projects.items():
            place = p.place
            if place.name in excluded_places:
                continue
            if place.manual_slots > 0 and place.auto_slots == 0:
                continue  # manual-only
            if p.time == 0 or p.outputs == {}:
                continue
            optimisable[name] = p
        return optimisable


    def summarize(self):
        """Print an overview of all projects and their dependencies."""
        for name, proj in self.projects.items():
            print(f"--- {name} ---")
            print(f"  Place: {proj.place.name}")
            print(f"  Time: {proj.time/600} min, Stamina: {proj.stamina}")
            print(f"  Inputs: {proj.inputs}")
            print(f"  Outputs: {proj.outputs}")
            if proj.dependencies:
                print(f"  Depends on: {proj.dependencies}")
            if proj.dependents:
                print(f"  Feeds into: {proj.dependents}")
            print()

    def total_requirements(self, plan: Dict[str, int]):
        """Compute total resource, time, and stamina requirements for a plan."""
        resource_balance = defaultdict(float)
        time_usage = defaultdict(float)
        stamina_usage = 0

        for proj_name, count in plan.items():
            proj = self.projects[proj_name]
            for res, q in proj.inputs.items():
                resource_balance[res] -= q * count
            for res, q in proj.outputs.items():
                resource_balance[res] += q * count

            time_usage[proj.place.name] += proj.time * count
            stamina_usage += proj.stamina * count

        return dict(resource_balance), dict(time_usage), stamina_usage
    
    def print_dependency_tree(self, target: str, depth=0, visited=None):
        """Recursively print all projects that contribute to producing 'target'."""
        if visited is None:
            visited = set()
        indent = "  " * depth

        if target not in self.projects:
            print(f"{indent}(unknown project: {target})")
            return

        proj = self.projects[target]
        print(f"{indent}{proj.name} ({proj.place.name})")

        # For each input resource, find which projects produce it
        for res, amount in proj.inputs.items():
            producers = self.resource_producers.get(res, [])
            if not producers:
                print(f"{indent}  needs {amount} × {res}  (no producer found)")
            else:
                for p in producers:
                    if p not in visited:
                        visited.add(p)
                        print(f"{indent}  needs {amount} × {res} from:")
                        self.print_dependency_tree(p, depth + 2, visited)



STATS = ["Farming", "Gathering", "Husbandry", "Cooking", "Managing", "Manufacturing"]
class Character:
    id: int
    name: str
    lvl: int
    skill_lvl: int
    stats: Dict[str, float]
    grades: Dict[str, tuple[str, float, float]]
    skill: Optional[tuple]

    def __init__(self, name, lvl, skill_lvl):
        self.name = name
        self.id = 0 if name == "Manual" else char_by_name[name]
        self.lvl = lvl
        self.skill_lvl = skill_lvl
        self.stats = self._calc_stats(override=BOOKS.get(name, {}), add_override=not ADD_OVERRIDE)
        self.grades = {k: get_grade(v) for k, v in self.stats.items()}
        self.skill = self._get_skill()

        self.time_used_today = 0
        self.current_stamina = int(self.stats.get("Stamina", 0))
        self.stamina_used_today = 0
        self.infinite_stamina = self.name in ("Workerjuu", "Manual")

    def __repr__(self):
        return f"Character(id={self.id}, name={self.name}, stats={self.stats}, skill={self.skill}"

    def _get_skill(self):
        skill_lvl = self.skill_lvl
        if not skill_lvl:
            return None
        if self.name in ("Workerjuu", "Manual"):
            return ("stamina", float("Infinity"), None)
        skill_id = char_data[self.id]["skill_id"]
        buff = buff_data[str(skill_id) + str(skill_lvl-1)]
        typ = BUFF_TYPES[buff["buff_type"]]
        if typ not in ("stat", "stamina", "bonus_chance"):
            use, bonus = buff["type_use"]
            return typ, use, bonus
        if typ == "bonus_chance":
            return typ, buff["type_use"][0], buff["type_use"][1:]
        return typ, [], buff["type_use"]

    def _calc_stats(self, override = {}, add_override = False):
        lvl = self.lvl
        if self.name in ("Workerjuu", "Manual"):
            return {"Farming": 1, "Gathering": 1, "Husbandry": 1, "Cooking": 1, "Managing": 1, "Manufacturing": 1, "Stamina": 999}
        data = char_data[self.id]
        completedBreaks, remainder = divmod(lvl, data["upgrade_level"][0])
        if completedBreaks > 4:
            completedBreaks = 4
        stats = {}
        for n, stat in enumerate(STATS):
            base = data["base_att"][n][1]
            extra = data["extra_max"][n][1] #Books
            growth = data["growth_att"][n][1]
            growthValue = 0
            for j in range(completedBreaks):
                growthValue += growth[j] * data["upgrade_level"][0]
            if (remainder > 0 and completedBreaks < len(growth)):
                growthValue += remainder * growth[completedBreaks]
            if stat in override:
                if add_override:
                    stats[stat] = int(override[stat] + base + growthValue)
                    continue
                stats[stat] = int(override[stat])
                continue
            stats[stat] = int(base + growthValue)
        stats["Stamina"] = data["power"]
        for i in range(completedBreaks+1):
            stats["Stamina"] += data["upgrade_power"][i]
        if "Stamina" in override:
            if add_override:
                stats["Stamina"] += override["Stamina"]
                return stats
            stats["Stamina"] = override["Stamina"]
        return stats
    
    def get_income(self, place:Place, value):
        """Get the actual income for a sale"""
        if not self.skill:
            return value
        typ, places, bonus = self.skill
        if typ != "sales":
            return value
        if place.id not in places:
            return value
        return int(value * (1 + bonus / 100))

    def get_time_bonus(self, project:Project):
        """Get the time taken by this project taking skills and stats into account"""
        grade, time_bonus, _ = get_grade(self.stats[project.attribute])
        buff = BUFFS.get(project.place.name, 0)
        if not self.skill:
            return int(project.time / (1 + time_bonus) / (1 + buff / 100))
        typ, places, bonus = self.skill
        if typ != "work":
            bonus = 0
        elif project.place.id not in places:
            bonus = 0
        return int(project.time / (1 + (bonus + buff) / 100) / (1 + time_bonus))
    
    def get_inputs(self, p:Project, all_p:Dict[str,Project], ltd_p:Dict[str,Project]):
        """Get inputs of p in terms of items that are produced by ltd_p"""
        dep = p.dependencies
        inputs = {}
        ltd_items = {i for p in ltd_p.values() for i in p.outputs}
        inp = p.inputs_man if self.name == "Manual" else p.inputs
        for i, n in inp.items():
            if i in ltd_items or not dep or i in FOUND_ITEMS:
                inputs[i] = n
            else:
                for d in dep:
                    dp = all_p[d]
                    if i in dp.outputs:
                        factor = n / dp.outputs[i]
                        sub_inputs = self.get_inputs(dp, all_p, ltd_p)
                        for si, sn in sub_inputs.items():
                            if si in inputs:
                                inputs[si] += sn * factor
                            else:
                                inputs[si] = sn * factor
                        break
        return inputs
    
    def get_yield(self, project:Project)  -> Dict[str, float]:
        """Get the outputs for the project considering character skills"""
        if self.name == "Manual":
            return project.outputs_man
        out = project.outputs#{k: v * (1 + RESEARCH.get(project.place, 0)) for k, v in project.outputs.items()}
        if self.skill is None:
            return out
        typ, places, bonus = self.skill
        if typ != "bonus_chance" or project.place.id not in places:
            return out
        bonus, chance = bonus
        return {k:v * bonus * chance / 100 for k,v in out.items()}
    
    def get_stamina_recov(self):
        """Return recovery per work unit (sec/10).""" #TODO: Read from char file and add skills if they ever change/fix that
        return 1/(300 * 10)

    
class CharacterManager:
    def __init__(self):
        self.chars: Dict[str, Character] = {}
        for k, v in CHARACTERS.items():
            self.chars[k] = Character(k, *v)

def filter_required_projects(projects, sellables):
    # projects[name] has inputs: dict of {input_item: quantity} and outputs
    required = set()
    stack = list(sellables)
    while stack:
        item = stack.pop()
        for pname, proj in projects.items():
            if item in proj.outputs:
                if pname not in required:
                    required.add(pname)
                    # also require its inputs
                    for inp_item in proj.inputs.keys():
                        stack.append(inp_item)
    # Return subset of project names and projects
    return {name: projects[name] for name in required}

SALE_CHARS = {"Cheshire": ("Café Manjuu", "Polar Bear Teahouse"), "Chao Ho": ("Golden Koi Restaurant",)}
def get_sales(item_name, char_names, cm:CharacterManager, d) -> float:
    """Get expected money based on item and assigned staff"""
    chars = [cm.chars[i] for i in char_names]
    item = itemdata[item_by_name[item_name]]
    sub_stat, sub_coef = item["sub_attribute"]
    sub = 2.4 + sum(c.grades[STATS[sub_stat-1]][2] for c in chars) * sub_coef / 100
    # print(STATS[sub_stat-1], sub)
    main = 0.6 + sum(c.grades["Managing"][2] for c in chars)
    # print(main)
    k = item_to_shop[item_name]
    v = SHOPS[k]
    rank = RANKS[v["rank"]]
    base = item["manage_influence"]/100 * main * sub * rank["sale_coeff"] // 1.6
    # print(base)
    maxi = rank["amount"]
    for char_name in char_names:
        if char_name in SALE_CHARS and k in SALE_CHARS[char_name]:
            maxi += 1
    maxi = d if d < maxi else maxi
    expected_sales = (clamp(base + rank["min"], 1, maxi) + clamp(base + rank["max"], 1, maxi)) / 2
    return expected_sales, expected_sales * max(c.get_income(PLACES[k],item["order_price"]) for c in chars)

import faulthandler
faulthandler.enable()
import numpy as np
from highspy import Highs, HighsModel, HighsVarType as HVT, kHighsInf as inf, ObjSense, HighsSolution

# -----------------------------
# Helper: COO -> CSC (no SciPy)
# -----------------------------
def coo_to_csc(num_cols, rows, cols, vals):
    """
    Convert coordinate (rows,cols,vals) lists to CSC arrays (start_, index_, value_).
    Returns start_, index_, value_ (lists compatible with highspy).
    """
    # Build list of nonzeros per column
    nnz = len(vals)
    if not (len(rows) == len(cols) == len(vals)):
        raise ValueError("rows, cols, vals must have same length")
    # Create array of indices sorted by (col, row) so columns are contiguous
    order = np.argsort(np.array(cols, dtype=int), kind="stable")
    cols_arr = np.array(cols, dtype=int)[order]
    rows_arr = np.array(rows, dtype=int)[order]
    vals_arr = np.array(vals, dtype=float)[order]

    start = [0]
    index = []
    value = []
    pos = 0
    for col in range(num_cols):
        # count entries for this column
        while pos < nnz and cols_arr[pos] < col:
            pos += 1
        while pos < nnz and cols_arr[pos] == col:
            index.append(int(rows_arr[pos]))
            value.append(float(vals_arr[pos]))
            pos += 1
        start.append(len(index))
    # validation
    assert len(start) == num_cols + 1
    assert start[-1] == len(index) == len(value)
    return start, index, value

# -----------------------------
# Model builder
# -----------------------------
def build_and_solve_big_model(workers:List[Character],
                              project_dict:Dict[str,Project],
                              item_list,
                              hours_per_day=24,
                              num_days=1,
                              max_runs_per_project=100,
                              time_limit=120.0,
                              gap = 1e-4):
    """
    Build the MIP and solve it with HiGHS.
    - workers: list of worker objects
    - project_dict: dict of names to project objects
    - item_list: list of sellable item names
    Returns dict with runs, total_runs, sold, and raw solution vector.
    """

    sellables = [i for i in item_list if i in item_to_shop]
    projects = list(project_dict.values())
    W = len(workers)
    J = len(projects)
    K = len(sellables)
    D = 8  # display slot limit + 1

    idx_from_worker = {workers[i].name: i for i in range(W)}
    manual_idx = idx_from_worker["Manual"]

    # --- variable indexing ---
    # x variables: x_{p,w}  (J * W variables)
    def idx_x(p, w): return p * W + w
    offset_x = 0
    n_x = J * W

    # y variables: y_{w1,w2,i,d}  (W * W * K * D variables) - huge
    offset_y = n_x
    y_vars = []
    y_index = {}
    vid = offset_y
    for i in range(K):
        item = sellables[i]
        shop = item_to_shop[item]
        staff = RANKS[SHOPS[shop]["rank"]]["staff"]
        for w1 in range(W):
            if w1 == manual_idx:
                continue
            for w2 in (range(w1 + 1, W) if staff == 2 else [None]):
                if w2 == manual_idx:
                    continue
                for d in range(1, D):
                    y_index[(w1, w2, i, d)] = vid
                    y_vars.append((w1, w2, i, d))
                    vid += 1
    n_y = len(y_vars)
    def idx_y(w1, w2, i, d=0): return y_index[(w1, w2, i, d)]

    # z variables: z_{s,w1,w2} for each shop s and pair w1,w2
    # Enumerate shops into a list for consistent indexing
    S = len(SHOPS)
    offset_z = offset_y + n_y
    z_vars = []     # list of (s_idx, w1, w2_or_None)
    z_index = {}    # map (s,w1,w2) -> variable index
    vid = offset_z
    for s_idx, shop in enumerate(SHOPS.values()):
        n_staff = RANKS[shop["rank"]]["staff"]
        if n_staff == 1:
            for w1 in range(W):
                z_index[(s_idx, w1, None)] = vid
                z_vars.append((s_idx, w1, None))
                vid += 1
        elif n_staff == 2:
            for w1 in range(W):
                for w2 in range(w1 + 1, W):
                    z_index[(s_idx, w1, w2)] = vid
                    z_vars.append((s_idx, w1, w2))
                    vid += 1
        else:
            raise NotImplementedError("Staff > 2 not implemented")
    n_z = len(z_vars)
    def idx_z(s_idx, w1, w2=None): return z_index[(s_idx, w1, w2)]

    # a variables: a_w for each worker w
    # Number of energy drinks consumed by worker w
    offset_a = offset_z + n_z
    a_vars = []     # list of w
    a_index = {}    # map w -> variable index
    vid = offset_a
    for w in range(W):
        if workers[w].name not in ("Workerjuu", "Manual"):
            a_index[w] = vid
            a_vars.append(w)
            vid += 1
    n_a = len(a_vars) #No Workerjuu
    def idx_a(w): return a_index[w]

    num_vars = n_x + n_y + n_z + n_a

    # --- variable bounds & integrality ---
    col_lower = [0.0] * num_vars
    col_upper = [0.0] * num_vars
    col_integrality = [HVT.kInteger] * num_vars  # default integer (1). We'll set continuous if desired.

    # x are integer counts
    for p in range(J):
        for w in range(W):
            vid = idx_x(p, w)
            col_lower[vid] = 0.0
            col_upper[vid] = float(max_runs_per_project * num_days)
            # col_integrality[vid] = HVT.kInteger

    # y are integer counts
    for vid in y_index.values():
        col_lower[vid] = 0.0
        col_upper[vid] = float(num_days)
        # col_integrality[vid] = HVT.kInteger

    # z are integer counts
    for vid in z_index.values():
        col_lower[vid] = 0.0
        col_upper[vid] = float(num_days)
        # col_integrality[vid] = HVT.kInteger

    # a are integer counts
    for vid in a_index.values():
        col_lower[vid] = 0.0
        col_upper[vid] = float(num_days * ENERGY_DRINKS)
        # col_integrality[vid] = HVT.kInteger

    # --- objective vector ---
    # profit = sum(income(w1,w2,i,d) * y_w1_w2_i_d)
    c = np.zeros(num_vars, dtype=float)
    sold_c = np.zeros(num_vars, dtype=float)
    for (w1,w2,i,d) in y_vars:
        item = sellables[i]
        vid = idx_y(w1, w2, i, d)
        sold_c[vid], value = get_sales(item, [workers[w1].name] + ([workers[w2].name] if w2 is not None else []), cm, d)
        c[vid] = value * MONEY_FACTOR

    # Optionally could subtract costs

    # -------------------------
    # Build constraints (COO triplets)
    # -------------------------
    rows = []
    cols = []
    vals = []
    row_lower = []
    row_upper = []
    r = 0  # row index counter

    # Helper to append a linear row (list of (var,coeff)), lower and upper bounds
    def add_row(coefs, lower, upper):
        nonlocal r
        for var_idx, coeff in coefs:
            rows.append(r)
            cols.append(var_idx)
            vals.append(coeff)
        row_lower.append(float(lower))
        row_upper.append(float(upper))
        r += 1

    # --- A) Linking shops z presence into per-worker time calculation ---
    
    # Basic numeric data arrays
    duration = np.array([[w.get_time_bonus(p) for p in projects] for w in workers], dtype=int) / HOUR
    stam_cost = np.array([p.stamina for p in projects], dtype=int)
    yields = np.array([[w.get_yield(p) for p in projects] for w in workers])
    costs = np.array([[w.get_inputs(p, pm.projects, project_dict) or {} for p in projects] for w in workers])

    # Worker stamina stats
    # init_stamina = np.array([getattr(w, "init_stamina", 100.0) for w in workers])
    recov = np.array([w.get_stamina_recov() for w in workers], dtype=float) * HOUR
    scdr = np.array([[i/j for i in stam_cost] for j in recov], dtype=float)
    edet = np.array([50 / r for r in recov], dtype=float)  # energy drink effective time

    

    total_hours = hours_per_day * num_days
    # 8 hours per shop assignment
    shop_time_cost = 8

    # POINTLESS DUE TO STAMINA ENFORCING THIS ANYWAY (no longer with energy drinks)
    # --- 1) Worker time capacity (for each worker w except exempt) ---
    for w_idx, wk in enumerate(workers):
        if getattr(wk, "infinite_stamina", False):
            continue  # Workerjuu & manual exception
        coefs = []
        # sum_p duration[p,w] * x_p_w
        for p_idx in range(J):
            vid = idx_x(p_idx, w_idx)
            coeff = duration[w_idx][p_idx]
            if coeff != 0:
                coefs.append((vid, coeff))
        # plus SUM_{s, w2} z_{s, w, w2} + SUM_{s, w1} z_{s, w1, w}
        for s_idx, shop in enumerate(SHOPS.values()):
            n_staff = RANKS[shop["rank"]]["staff"]
            if n_staff == 1:
                vid = idx_z(s_idx, w_idx, None)
                coefs.append((vid, shop_time_cost))
                continue
            for w2 in range(w_idx+1, W):
                vid = idx_z(s_idx, w_idx, w2)
                coefs.append((vid, shop_time_cost))
            for w1 in range(w_idx):
                vid = idx_z(s_idx, w1, w_idx)
                coefs.append((vid, shop_time_cost))
        # Constraint: sum(...) ≤ total_hours
        add_row(coefs, 0, total_hours)

    # --- 2) Stamina constraint per worker ---
    # sum((stam_cost - energy) / recov + time * x) + shop_time ≤ 24
    for w_idx, wk in enumerate(workers):
        if getattr(wk, "infinite_stamina", False):
            continue
        coefs = []
        energy = edet[w_idx]
        vid = idx_a(w_idx)
        coefs.append((vid, -energy))
        # sum_j (stam_cost_j * x_jw)
        for p_idx in range(J):
            vid = idx_x(p_idx, w_idx)
            cost = scdr[w_idx][p_idx] + duration[w_idx][p_idx]
            if cost != 0.0:
                coefs.append((vid, cost))
        # include z contributions to not recovering
        for s_idx, shop in enumerate(SHOPS.values()):
            n_staff = RANKS[shop["rank"]]["staff"]
            if n_staff == 1:
                vid = idx_z(s_idx, w_idx, None)
                coefs.append((vid, shop_time_cost))
                continue
            for w2 in range(w_idx+1, W):
                vid = idx_z(s_idx, w_idx, w2)
                coefs.append((vid, shop_time_cost))
            for w1 in range(w_idx):
                vid = idx_z(s_idx, w1, w_idx)
                coefs.append((vid, shop_time_cost))
        rhs = total_hours
        add_row(coefs, 0, rhs)

    # --- 3) Place auto_slots aggregate: sum durations of projects in place ≤ auto_slots * 24h ---
    for pname, place in PLACES.items():
        auto = place.auto_slots
        manual = place.manual_slots
        penalty = place.auto_slot_penalty or 1
        manualw_idx = idx_from_worker["Manual"]
        coefs = []
        if manual > 0:
            for p_idx, proj in enumerate(projects):
                if proj.place.name != pname:
                    continue
                vid = idx_x(p_idx, manualw_idx)
                coeff = proj.time# * 2 / 3 / HOUR TODO: MANUAL BUFF GONE
                if coeff != 0.0:
                    coefs.append((vid, coeff))
            # add_row(coefs, 0, manual * (total_hours - downtime_hours))
            # continue
        if auto <= 0:
            continue
        for p_idx, proj in enumerate(projects):
            if proj.place.name != pname:
                continue
            for w_idx in range(W):
                if w_idx == manualw_idx:
                    continue
                vid = idx_x(p_idx, w_idx)
                coeff = duration[w_idx][p_idx] * penalty
                if coeff != 0.0:
                    coefs.append((vid, coeff))
        if manual == 0:
            add_row(coefs, 0, auto * total_hours)
        else:
            add_row(coefs, 0, manual * total_hours)

    # --- 4) Positive item balance (for each item ensure production ≥ 0) ---
    # total produced + found ≥ total consumed + sold
    # Also add seasonal points score
    sold_item_idx_map = {name: k for k, name in enumerate(sellables)}
    item_balance = {}
    item_balance = {item: {"plus": [], "minus": [], "sold": []} for item in item_by_name}
    for k_idx, item in enumerate(item_by_name):
        if item == "Development Funds" and not DEDUCT_COST:
            continue
        value = itemdata[item_by_name[item]]["pt_num"] * SEASON_PTS_FACTOR
        lower_bound = -FOUND_ITEMS.get(item, 0.0) * num_days
        coefs = []
        # produced by projects
        for p_idx in range(J):
            balance = 0
            for w_idx in range(W):
                inp = costs[w_idx][p_idx]
                balance -= float(inp.get(item, 0.0))
                outp = yields[w_idx][p_idx].get(item, 0.0)
                out_q = balance + outp
                if out_q == 0.0:
                    continue
                vid = idx_x(p_idx, w_idx)
                coefs.append((vid, out_q))
                item_balance[item]["plus"].append((vid, outp))
                item_balance[item]["minus"].append((vid, -balance))
        if item == "Development Funds":
            for vid, out_q in coefs: c[vid] = out_q * MONEY_FACTOR
            continue
        if item not in item_to_shop:
            for vid, out_q in coefs: c[vid] += out_q * value
            add_row(coefs, lower_bound, inf)
            continue
        # subtract sold units (y)
        shop = item_to_shop[item]
        staff = RANKS[SHOPS[shop]["rank"]]["staff"]
        for w1 in range(W):
            if w1 == manual_idx:
                continue
            for d in range(1,D):
                for w2 in (range(w1+1,W) if staff == 2 else [None]):
                    if w2 == manual_idx:
                        continue
                    k_idx = sold_item_idx_map[item]
                    vid = idx_y(w1, w2, k_idx, d)
                    coefs.append((vid, -sold_c[vid]))
                    item_balance[item]["sold"].append((vid, sold_c[vid]))
        for vid, out_q in coefs: c[vid] += out_q * value
        add_row(coefs, lower_bound, inf)

    # --- 5) Unique display per item: sum_y over all w1,w2,d ≤ 1 for each item i ---
    for k_idx in range(K):
        staff = RANKS[SHOPS[item_to_shop[sellables[k_idx]]]["rank"]]["staff"]
        coefs = []
        for w1 in range(W):
            if w1 == manual_idx:
                continue
            for w2 in (range(w1+1, W) if staff == 2 else [None]):
                if w2 == manual_idx:
                    continue
                for d in range(1,D):
                    coefs.append((idx_y(w1, w2, k_idx, d), 1.0))
        add_row(coefs, 0, num_days)

    # --- 6) Linking y and z: sum(y for d) ≤ z for all S,w1,w2,i in S ---
    # This ensures z is equal to the minimum amount of days w1, w2 worked in shop S
    for s_idx, pname in enumerate(SHOPS):
        # for each pair w1,w2 and each item i belonging to this place
        shop = SHOPS[pname]
        items_in_shop = [sold_item_idx_map[i] for i in shop["meals"] if i in sold_item_idx_map]
        staff = RANKS[shop["rank"]]["staff"]
        slots = RANKS[shop["rank"]]["slots"]
        for w1 in range(W):
            if w1 == manual_idx:
                continue
            for w2 in (range(w1+1, W) if staff == 2 else [None]):
                if w2 == manual_idx:
                    continue
                zvid = idx_z(s_idx, w1, w2)
                for k_idx in items_in_shop:
                    # sum_d y_w1_w2_i_d ≤ z_s_w1_w2 <=> sum_d y - z ≤ 0
                    # sum_d y = Amount of days item i was put on display with staff w1, w2
                    coefs = []
                    for d in range(1,D):
                        coefs.append((idx_y(w1, w2, k_idx, d), 1.0))
                    coefs.append((zvid, -1.0))
                    add_row(coefs, -inf, 0.0)
                # z ≤ sum_d,i y <=> sum_d,i y - z ≥ 0
                # sum_d,i y ≤ slots * z <=> sum_d,i y - slots * z ≤ 0
                # sum_d,i y = Amount of times any item was put on display with staff w1, w2
                coefs = []
                for k_idx in items_in_shop:
                    for d in range(1,D):
                        coefs.append((idx_y(w1, w2, k_idx, d), 1.0))
                add_row(coefs + [(zvid, -1.0)], 0, inf)
                add_row(coefs + [(zvid, -slots)], -inf, 0.0)

    # --- 7) Only one combination of workers per shop and day: sum_w_w z ≤ days per shop S ---
    for s_idx, pname in enumerate(SHOPS):
        staff = RANKS[SHOPS[pname]["rank"]]["staff"]
        coefs = []
        for w1 in range(W):
            for w2 in (range(w1+1, W) if staff == 2 else [None]):
                coefs.append((idx_z(s_idx, w1, w2), 1.0))
        add_row(coefs, 0, num_days)

    # --- 8) slots(S) constraint: sum(y over w1,w2,d,i in S) ≤ slots(S) ---
    # I think this is pointless now
    # for s_idx, pname in enumerate(SHOPS):
    #     shop = SHOPS[pname]
    #     rank = RANKS[shop["rank"]]
    #     slots = rank["slots"]
    #     staff = rank["staff"]
    #     coefs = []
    #     items_in_shop = [sold_item_idx_map[i] for i in shop["meals"] if i in sold_item_idx_map]
    #     for w1 in range(W):
    #         for w2 in (range(w1+1, W) if staff == 2 else [None]):
    #             for k_idx in items_in_shop:
    #                 for d in range(1,D):
    #                     coefs.append((idx_y(w1, w2, k_idx, d), 1.0))
    #     add_row(coefs, 0, float(slots) * num_days)
    
    # --- New 8) Only 2 shifts per day: sum_s z ≤ 2 * days
    for w in range(W):
        coefs = []
        for (s_idx, w1, w2) in z_vars:
            if w == w1 or w == w2:
                vid = idx_z(s_idx, w1, w2)
                coefs.append((vid, 1.0))
        add_row(coefs, 0, cfg.get("staff shifts", 2) * num_days)

    # --- 9) Energy drink constraint: sum(a_w over w) ≤ energy drinks
    add_row([(vid,1) for vid in a_index.values()], 0, ENERGY_DRINKS * num_days)

    # -------------------------
    # Convert COO -> CSC
    # -------------------------
    num_constraints = r
    start_, index_, value_ = coo_to_csc(num_vars, rows, cols, vals)


    # After: start_, index_, value_ = coo_to_csc(num_cols, rows, cols, vals)
    num_constraints = r
    # Basic validation
    if not (isinstance(start_, list) and isinstance(index_, list) and isinstance(value_, list)):
        raise RuntimeError("coo_to_csc did not return lists")

    # start_ length must be num_cols + 1
    if len(start_) != num_vars + 1:
        raise RuntimeError(f"start_ length mismatch: expected {num_vars+1}, got {len(start_)}")

    # each index must be a valid row index 0 .. num_constraints-1
    if index_:
        max_row_index = max(index_)
        if max_row_index >= num_constraints or min(index_) < 0:
            raise RuntimeError(f"a_matrix index_ contains invalid row index: min {min(index_)}, max {max_row_index}, num_constraints {num_constraints}")

    # ensure last start equals total nnz
    if start_[-1] != len(index_) or start_[-1] != len(value_):
        raise RuntimeError(f"CSC sizing mismatch: start_[-1]={start_[-1]} vs nnz={len(index_)} / {len(value_)}")

    # final safety convert to plain python ints/floats (avoid numpy dtypes sneaking in)
    start_ = [int(x) for x in start_]
    index_ = [int(x) for x in index_]
    value_ = [float(x) for x in value_]

    # -------------------------
    # Build HighsModel
    # -------------------------
    model = HighsModel()
    lp = model.lp_
    lp.num_col_ = num_vars
    lp.num_row_ = num_constraints
    lp.sense_ = ObjSense.kMaximize  # maximize
    lp.offset_ = 0.0
    lp.col_cost_ = c.tolist()
    lp.col_lower_ = [float(x) for x in col_lower]
    lp.col_upper_ = [float(x) for x in col_upper]
    lp.integrality_ = col_integrality
    lp.row_lower_ = [float(x) for x in row_lower]
    lp.row_upper_ = [float(x) for x in row_upper]
    lp.a_matrix_.start_ = start_
    lp.a_matrix_.index_ = index_
    lp.a_matrix_.value_ = value_

    # -------------------------
    # Solve
    # -------------------------
    highs = Highs()
    # print("Highs initialised")
    highs.passModel(model)
    # print("Model passed to Highs")
    highs.setOptionValue("log_to_console", cfg.get("print log", False))
    highs.setOptionValue("time_limit", float(time_limit))
    highs.setOptionValue("mip_rel_gap", gap)
    # highs.readSolution("solution", 0)

    # print("Starting solver...if this prints \"Segmentation Fault\", try installing highspy 1.9 as the newest versions have a windows-specific bug.")

    # try:
    #     data = np.load(f"solution_{CFG_NAME}.npy")
    #     if len(data) == num_vars:
    #         sol = HighsSolution()
    #         sol.col_value = data
    #         highs.setSolution(sol)
    # except OSError:
    #     print("ERROR: OS Error")
    #     pass
    # data = load_solution_sparse(f"solution_{CFG_NAME}.json")
    # if data:
    #     nz = data["nonzero"]
    #     num = data["num_vars"]
    #     indices = [i for i in range(num)]
    #     val = [0]*num
    #     for i in nz:
    #         val[i["idx"]] = i["val"]
    #     col = np.zeros(num)
    #     col[indices] = val

    #     num = len(nz)
    #     indices = [i["idx"] for i in nz]
    #     val = [i["val"] for i in nz]
    #     if num == num_vars:
    #         # sol = HighsSolution()
    #         # sol.col_value = col
    #         highs.setSolution(num, np.array(indices, dtype=np.int32), np.array(val, dtype=np.float16))
    #         # highs.setSolution(sol)
            
    highs.run()

    sol = highs.getSolution()
    highs.writeSolution("log.txt", 1)
    # highs.writeSolution("solution", 0)
    
    # np.save(f"test.npy", sol.col_value)
    # sol = HighsSolution()
    # sol.col_value = np.load(f"test.npy")

    # highs.setSolution(sol)
    # print("Test rerun")
    # highs.run()

    xvec = np.array(sol.col_value)
    # extract results
    x_wj = xvec[offset_x:offset_x + n_x].reshape((J, W)).T #transpose to W x J
    y_flat = xvec[offset_y:offset_y + n_y]
    z_flat = xvec[offset_z:offset_z + n_z]
    a_flat = xvec[offset_a:offset_a + n_a]

    # Build a readable summary for sold items
    sold = {}
    for w1 in range(W):
        if w1 == manual_idx:
            continue
        for i_idx, item in enumerate(sellables):
            staff = RANKS[SHOPS[item_to_shop[item]]["rank"]]["staff"]
            if staff == 1:
                for d in range(1,D):
                    vid = idx_y(w1, None, i_idx, d)
                    val = xvec[vid]
                    for i in range(round(val)):
                        sold.setdefault(sellables[i_idx], []).append((workers[w1].name, "Empty", d))
            else:
                for w2 in range(w1+1,W):
                    if w2 == manual_idx:
                        continue
                    for d in range(1,D):
                        vid = idx_y(w1, w2, i_idx, d)
                        val = xvec[vid]
                        for i in range(round(val)):
                            sold.setdefault(sellables[i_idx], []).append((workers[w1].name, workers[w2].name, d))

    balance = {}
    for item, parts in item_balance.items():
        if not any(parts.values()):
            continue
        total = FOUND_ITEMS.get(item, 0) * num_days
        balance[item] = {}
        for vid, coeff in parts["plus"]:
            total += coeff * xvec[vid]
            balance[item]["produced"] = total
        total = 0
        for vid, coeff in parts["minus"]:
            total += coeff * xvec[vid]
            balance[item]["consumed"] = total
        total = 0
        for vid, coeff in parts["sold"]:
            total += coeff * xvec[vid]
            balance[item]["sold"] = total

    drunk = {}
    for w, i in a_index.items():
        x = round(xvec[i])
        if x:
            drunk[workers[w].name] = x

    # with open("presolve", "w", encoding="utf-8") as f:
    #     json.dump(xvec.flatten().tolist(), f, ensure_ascii=False)
    # np.save(f"solution_{CFG_NAME}", xvec)
    # dump_solution_sparse(xvec, f"solution_{CFG_NAME}.json")

    return {
        "xvec": xvec,
        "x_wj": x_wj,
        "y_flat": y_flat,
        "z_flat": z_flat,
        "a_flat": a_flat,
        "sold": sold,
        "objective": float(np.dot(c, xvec)),
        "balance": balance,
        "drunk": drunk
    }

def dump_solution_sparse(xvec, path="solution.json"):
    nz = np.nonzero(np.abs(xvec) > 1e-9)[0]
    data = {
        "num_vars": len(xvec),
        "nonzero": [
            {"idx": int(i), "val": float(xvec[i])}
            for i in nz
        ]
    }
    with open(path, "w") as f:
        json.dump(data, f)

def load_solution_sparse(path="solution.json"):
    try:
        with open(path, "r") as f:
            data = json.load(f)
    except FileNotFoundError:
        return None
    return data

def pretty_print_time(seconds:float):
    """Convert seconds to H:M:S string."""
    seconds = round(seconds)
    h = seconds // 3600
    m = (seconds % 3600) // 60
    s = seconds % 60
    return f"{h}h {m:>2}m {s:>2}s" if h > 0 else f"{m:>2}m {s:>2}s" if m > 0 else f"{s:>2}s"

def pretty_print_results(result, workers: List[Character], projects:List[Project], item_list, limit=15, days=1):
    """
    Pretty-print the optimization results returned by build_and_solve_big_model().
    - result: dict returned by build_and_solve_big_model()
    - workers: list of Character objects
    - projects: list of Project objects
    - item_list: list of item names
    - limit: max number of lines per section (for readability)
    """
    if result is None:
        print("⚠️ No result to display.")
        return

    x_wj = result["x_wj"]
    sold = result.get("sold", {})
    obj = result.get("objective", 0.0)
    drunk = result["drunk"]

    project_dict = {p.name: p for p in projects}

    print("\n" + "=" * 111)
    print(f"OPTIMIZATION RESULT SUMMARY")
    print("=" * 111)
    print(f"Objective value: {obj:,.2f}")
    # print(f"Total produced (nonzero x): {(x_wj > 1e-6).sum()} entries")
    # print(f"Total sold items: {sum(len(v) for v in sold.values())}")
    # print(f"Distinct sold item types: {len(sold)}\n")

    for k,v in drunk.items():
        print(f"{k} drank {v} energy drinks.")

    # --- Per-worker breakdown ---
    print("\nWorker assignments (top projects):")
    lines = 0
    place_time = defaultdict(int)
    bought = defaultdict(int)
    for w_idx, w in enumerate(workers):
        total_time = 0
        runs = [(projects[p_idx], x_wj[w_idx, p_idx])
                for p_idx in range(len(projects))
                if x_wj[w_idx, p_idx] > 1e-6]
        if not runs:
            continue
        print(f"\n  {w.name}:")
        for p, val in sorted(runs, key=lambda x: -x[1])[:limit]:
            inputs = w.get_inputs(p, pm.projects, project_dict)
            if "Development Funds" in inputs:
                bought[p.name] += val
            t = w.get_time_bonus(p) / WORK_PER_SECOND * val
            if w.name == "Manual":
                if PLACES[p.place.name].manual_slots:
                    t = p.time / WORK_PER_SECOND * val #*2/3 TODO: MANUAL
            print(f"    {p.name:<35} × {val:>8.2f} ({pretty_print_time(t):>13})")
            lines += 1
            if lines > limit:
                print("    ...")
                break
            total_time += t
            place_time[p.place.name] += t
        print(f"    Total time: {pretty_print_time(total_time)}")
    
    # --- Place utilization ---
    print("\nSlot utilization:")
    for p,t in place_time.items():
        pname = p
        place = PLACES.get(pname, None)
        total_time = (place.manual_slots or place.auto_slots) * (24 * 3600)
        
        print(f"  {pname:<42} {pretty_print_time(t):>14} / {pretty_print_time(total_time * num_days):>14}")
    print()

    # --- Seasonal points ---
    print("Item balance:")
    print(f"  {'Item':<35} {'Produced':>10} {'Consumed':>10} {'Sold':>8} {'Net':>8} {'Dev Points':>10}")
    total_pts = 0
    for k, v in result["balance"].items():
        if k == "Development Funds":
            continue
        if any(v.values()):
            produced = v.get("produced", 0)
            consumed = v.get("consumed", 0)
            sold_ = v.get("sold", 0)
            net = produced - consumed - sold_
            pts = net * itemdata[item_by_name[k]]["pt_num"]
            print(f"  {k:<35} {produced:>10.2f} {consumed:>10.2f} {sold_:>8.2f} {net:>8.2f} {pts:>10.2f}")
            total_pts += pts
    print("-" * 111)
    print(f"  {'TOTAL':<35} {'':>10} {'':>10} {'':>8} {'':>8} {total_pts:>10.2f}")

    # --- Sold items ---
    print("\nSold items:")
    total = 0
    previous_line = ''
    lines = defaultdict(list)
    shop_totes = defaultdict(int)
    for i, (item, sales) in enumerate(sold.items()):
        if i >= limit:
            print("  ...")
            break
        for (w1, w2, d) in sales:
            w2_display = ("& " + w2) if w2 != "Empty" else ""
            val, income = get_sales(item, [w1] + ([w2] if w2 != "Empty" else []), cm, d)
            total += income
            shop = item_to_shop[item]
            shop_totes[shop] += income
            lines[shop].append(f"  {item:<37} × {val:>8.2f} sold by {w1:<14} {w2_display.replace("Leonardo da Vinci", "LdV"):<14} for {income:>8.1f} (disp {d})")
    for i in SHOPS:
        if not lines[i]:
            continue
        print(i)
        for line in sorted(lines[i]):
            if not previous_line:
                previous_line = line
                c = 1
                continue
            if line == previous_line:
                c += 1
                continue
            c_str = f"× {c}" if c > 1 else ""
            print(previous_line, c_str)
            previous_line = line
            c = 1
        c_str = f"× {c}" if c > 1 else ""
        print(previous_line, c_str)
        previous_line = ''
        print(f"Total:{shop_totes[i]:>95.1f}")
            
    print("=" * 111)
    print(f"Total income: {total:>87.1f}\n")

    # --- Bought items ---
    print("Seeds bought:")
    price = 0
    for p_name, amt in bought.items():
        p = project_dict[p_name]
        cost = p.cost * amt
        price += cost
        inp = p.inputs
        print(f"  {list(inp)[0]:<37} × {amt:>8.2f} {" "*37} for {cost:>8.1f}")
    print("=" * 111)
    print(f"Total losses: {price:>87.1f}\n")
    print("=" * 111)
    print(f"Total profit: {total-price:>87.1f}\n")



if __name__ == "__main__":
    pm = ProjectManager()
    cm = CharacterManager()
    pm.load()
    # worth = [i for j in SHOPS.values() for i in j["meals"] if itemdata[item_by_name[i]]["order_price"] > pm.projects[i].cost]
    worth = [i for j in SHOPS.values() for i in j["meals"]]
    worth += [i for i in FACTORIES.values() for i in i]
    worth += PRODUCTION
    worth = filter_required_projects(pm.projects, worth)
    p = {k:v for k,v in worth.items() if k in pm.optimisable_projects()}
    # p = pm.optimisable_projects()

    num_days = cfg.get("number of days", 1)
    # pm.summarize()


    # Example: one cycle of each project
    # plan = {p: 1 for p in pm.projects}
    # # plan = {"Fruity & Fruitier": 1}
    # resources, time_use, stamina = pm.total_requirements(plan)
    # pm.print_dependency_tree("Fruity & Fruitier")

    # print("Total resource balance:", resources)
    # print("Time usage by place:", time_use)
    # print("Total stamina used:", stamina)
    result = build_and_solve_big_model(
        workers = [i for i in cm.chars.values() if i.lvl],
        project_dict = p,
        item_list = worth,
        hours_per_day=cfg.get("hours per day", 24),
        num_days=num_days,
        max_runs_per_project=cfg.get("max project runs per day", 10000) * num_days,
        time_limit=cfg.get("time limit", 300),
        gap = cfg.get("gap", 0.05)
    )
    pretty_print_results(result, [i for i in cm.chars.values() if i.lvl], list(p.values()), worth, limit=1500, days=num_days)
    # print("Optimization result:", result)
