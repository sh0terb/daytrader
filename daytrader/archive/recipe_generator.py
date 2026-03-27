#!/usr/bin/env python3
"""
Minecraft Recipe Generator
Generates crafting recipes in JSON format for Minecraft data packs.
Supports shaped, shapeless, and smelting recipes.

Usage:
    python recipe_generator.py --help
"""

import json
import argparse
from pathlib import Path
from typing import Dict, List, Union, Optional


class RecipeGenerator:
    """Generate Minecraft recipes in JSON format."""
    
    def __init__(self, namespace: str = "minecraft"):
        self.namespace = namespace
    
    def _format_item(self, item: str) -> str:
        """Format item ID with namespace if not already present."""
        if ":" in item:
            return item
        return f"{self.namespace}:{item}"
    
    def shaped_crafting(
        self,
        result: str,
        count: int = 1,
        pattern: List[str] = None,
        ingredients: Dict[str, Union[str, List[str]]] = None,
        group: Optional[str] = None
    ) -> Dict:
        """
        Create a shaped crafting recipe.
        
        Args:
            result: Item ID of the result (e.g., 'diamond_sword')
            count: Number of items to craft (default: 1)
            pattern: Crafting pattern as list of strings (e.g., [' S ', ' S ', ' W '])
            ingredients: Mapping of characters to item IDs (e.g., {'S': 'stick', 'W': 'planks'})
            group: Optional recipe group for grouping in recipe book
        """
        if pattern is None:
            pattern = []
        if ingredients is None:
            ingredients = {}
        
        recipe = {
            "type": "minecraft:crafting_shaped",
            "pattern": pattern
        }
        
        if group:
            recipe["group"] = group
        
        # Format ingredients
        key = {}
        for char, item in ingredients.items():
            if isinstance(item, list):
                # Multiple items for one slot (tag)
                key[char] = {"tag": item[0]}
            else:
                key[char] = {"item": self._format_item(item)}
        
        recipe["key"] = key
        
        # Result
        recipe["result"] = {
            "item": self._format_item(result),
            "count": count
        }
        
        return recipe
    
    def shapeless_crafting(
        self,
        result: str,
        count: int = 1,
        ingredients: List[Union[str, Dict]] = None,
        group: Optional[str] = None
    ) -> Dict:
        """
        Create a shapeless crafting recipe.
        
        Args:
            result: Item ID of the result
            count: Number of items to craft (default: 1)
            ingredients: List of ingredient items
            group: Optional recipe group
        """
        if ingredients is None:
            ingredients = []
        
        recipe = {
            "type": "minecraft:crafting_shapeless"
        }
        
        if group:
            recipe["group"] = group
        
        # Format ingredients
        formatted_ingredients = []
        for ingredient in ingredients:
            if isinstance(ingredient, dict):
                formatted_ingredients.append(ingredient)
            elif isinstance(ingredient, str):
                if ingredient.startswith("#"):
                    # Tag
                    formatted_ingredients.append({"tag": ingredient[1:]})
                else:
                    formatted_ingredients.append({"item": self._format_item(ingredient)})
        
        recipe["ingredients"] = formatted_ingredients
        
        # Result
        recipe["result"] = {
            "item": self._format_item(result),
            "count": count
        }
        
        return recipe
    
    def smelting(
        self,
        result: str,
        ingredient: Union[str, List[str]],
        experience: float = 0.1,
        cooking_time: int = 200,
        group: Optional[str] = None
    ) -> Dict:
        """
        Create a smelting recipe.
        
        Args:
            result: Item ID of the result
            ingredient: Input item(s) to smelt
            experience: Experience gained per smelt
            cooking_time: Cooking time in ticks (200 = 10 seconds)
            group: Optional recipe group
        """
        recipe = {
            "type": "minecraft:smelting"
        }
        
        if group:
            recipe["group"] = group
        
        # Ingredient
        if isinstance(ingredient, list):
            recipe["ingredient"] = {"tag": ingredient[0]}
        elif ingredient.startswith("#"):
            recipe["ingredient"] = {"tag": ingredient[1:]}
        else:
            recipe["ingredient"] = {"item": self._format_item(ingredient)}
        
        # Result and settings
        recipe["result"] = self._format_item(result)
        recipe["experience"] = experience
        recipe["cookingtime"] = cooking_time
        
        return recipe
    
    def blasting(
        self,
        result: str,
        ingredient: Union[str, List[str]],
        experience: float = 0.1,
        cooking_time: int = 100,
        group: Optional[str] = None
    ) -> Dict:
        """Create a blasting (blast furnace) recipe."""
        recipe = self.smelting(result, ingredient, experience, cooking_time, group)
        recipe["type"] = "minecraft:blasting"
        return recipe
    
    def smoking(
        self,
        result: str,
        ingredient: Union[str, List[str]],
        experience: float = 0.1,
        cooking_time: int = 100,
        group: Optional[str] = None
    ) -> Dict:
        """Create a smoking (smoker) recipe."""
        recipe = self.smelting(result, ingredient, experience, cooking_time, group)
        recipe["type"] = "minecraft:smoking"
        return recipe
    
    def campfire_cooking(
        self,
        result: str,
        ingredient: Union[str, List[str]],
        experience: float = 0.1,
        cooking_time: int = 600,
        group: Optional[str] = None
    ) -> Dict:
        """Create a campfire cooking recipe."""
        recipe = self.smelting(result, ingredient, experience, cooking_time, group)
        recipe["type"] = "minecraft:campfire_cooking"
        return recipe
    
    def stonecutting(
        self,
        result: str,
        count: int = 1,
        ingredient: Union[str, List[str]] = None,
        group: Optional[str] = None
    ) -> Dict:
        """
        Create a stonecutting recipe.
        
        Args:
            result: Item ID of the result
            count: Number of items to produce
            ingredient: Input item(s)
            group: Optional recipe group
        """
        recipe = {
            "type": "minecraft:stonecutting"
        }
        
        if group:
            recipe["group"] = group
        
        # Ingredient
        if isinstance(ingredient, list):
            recipe["ingredient"] = {"tag": ingredient[0]}
        elif ingredient and ingredient.startswith("#"):
            recipe["ingredient"] = {"tag": ingredient[1:]}
        elif ingredient:
            recipe["ingredient"] = {"item": self._format_item(ingredient)}
        
        # Result
        recipe["result"] = self._format_item(result)
        recipe["count"] = count
        
        return recipe
    
    def save_recipe(self, recipe: Dict, filename: str, output_dir: str = "."):
        """Save a recipe to a JSON file."""
        output_path = Path(output_dir)
        output_path.mkdir(parents=True, exist_ok=True)
        
        file_path = output_path / f"{filename}.json"
        with open(file_path, "w") as f:
            json.dump(recipe, f, indent=2)
        
        return file_path


def main():
    parser = argparse.ArgumentParser(
        description="Generate Minecraft recipes for data packs",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Shaped recipe (pickaxe)
  python recipe_generator.py shaped --result diamond_pickaxe --pattern "DDD| S | S " --key D=diamond S=stick

  # Shapeless recipe (dye)
  python recipe_generator.py shapeless --result white_dye --count 2 --ingredients bone_meal bone_meal

  # Smelting recipe
  python recipe_generator.py smelting --result iron_ingot --ingredient iron_ore --experience 0.7

  # Using tags
  python recipe_generator.py shaped --result torch --pattern "C|S" --key C=#coals S=stick
        """
    )
    
    parser.add_argument("--namespace", default="minecraft", help="Default namespace (default: minecraft)")
    parser.add_argument("--output-dir", default="recipes", help="Output directory (default: recipes)")
    
    subparsers = parser.add_subparsers(dest="command", help="Recipe type")
    
    # Shaped crafting
    shaped_parser = subparsers.add_parser("shaped", help="Shaped crafting recipe")
    shaped_parser.add_argument("--result", required=True, help="Result item ID")
    shaped_parser.add_argument("--count", type=int, default=1, help="Result count")
    shaped_parser.add_argument("--pattern", required=True, help="Crafting pattern (use | for new line, e.g., 'AAA|ABA|AAA')")
    shaped_parser.add_argument("--key", nargs="+", help="Key mappings (e.g., A=stick B=flint)")
    shaped_parser.add_argument("--group", help="Recipe group")
    shaped_parser.add_argument("--filename", help="Output filename (default: result name)")
    
    # Shapeless crafting
    shapeless_parser = subparsers.add_parser("shapeless", help="Shapeless crafting recipe")
    shapeless_parser.add_argument("--result", required=True, help="Result item ID")
    shapeless_parser.add_argument("--count", type=int, default=1, help="Result count")
    shapeless_parser.add_argument("--ingredients", nargs="+", required=True, help="Ingredient list")
    shapeless_parser.add_argument("--group", help="Recipe group")
    shapeless_parser.add_argument("--filename", help="Output filename")
    
    # Smelting
    smelting_parser = subparsers.add_parser("smelting", help="Smelting recipe")
    smelting_parser.add_argument("--result", required=True, help="Result item ID")
    smelting_parser.add_argument("--ingredient", required=True, help="Ingredient item")
    smelting_parser.add_argument("--experience", type=float, default=0.1, help="Experience gained")
    smelting_parser.add_argument("--cooking-time", type=int, default=200, help="Cooking time in ticks")
    smelting_parser.add_argument("--group", help="Recipe group")
    smelting_parser.add_argument("--filename", help="Output filename")
    
    # Blasting
    blasting_parser = subparsers.add_parser("blasting", help="Blasting recipe")
    blasting_parser.add_argument("--result", required=True, help="Result item ID")
    blasting_parser.add_argument("--ingredient", required=True, help="Ingredient item")
    blasting_parser.add_argument("--experience", type=float, default=0.1, help="Experience gained")
    blasting_parser.add_argument("--cooking-time", type=int, default=100, help="Cooking time in ticks")
    blasting_parser.add_argument("--group", help="Recipe group")
    blasting_parser.add_argument("--filename", help="Output filename")
    
    # Smoking
    smoking_parser = subparsers.add_parser("smoking", help="Smoking recipe")
    smoking_parser.add_argument("--result", required=True, help="Result item ID")
    smoking_parser.add_argument("--ingredient", required=True, help="Ingredient item")
    smoking_parser.add_argument("--experience", type=float, default=0.1, help="Experience gained")
    smoking_parser.add_argument("--cooking-time", type=int, default=100, help="Cooking time in ticks")
    smoking_parser.add_argument("--group", help="Recipe group")
    smoking_parser.add_argument("--filename", help="Output filename")
    
    # Campfire cooking
    campfire_parser = subparsers.add_parser("campfire", help="Campfire cooking recipe")
    campfire_parser.add_argument("--result", required=True, help="Result item ID")
    campfire_parser.add_argument("--ingredient", required=True, help="Ingredient item")
    campfire_parser.add_argument("--experience", type=float, default=0.1, help="Experience gained")
    campfire_parser.add_argument("--cooking-time", type=int, default=600, help="Cooking time in ticks")
    campfire_parser.add_argument("--group", help="Recipe group")
    campfire_parser.add_argument("--filename", help="Output filename")
    
    # Stonecutting
    stonecutting_parser = subparsers.add_parser("stonecutting", help="Stonecutting recipe")
    stonecutting_parser.add_argument("--result", required=True, help="Result item ID")
    stonecutting_parser.add_argument("--count", type=int, default=1, help="Result count")
    stonecutting_parser.add_argument("--ingredient", required=True, help="Ingredient item")
    stonecutting_parser.add_argument("--group", help="Recipe group")
    stonecutting_parser.add_argument("--filename", help="Output filename")
    
    args = parser.parse_args()
    
    if not args.command:
        parser.print_help()
        return
    
    generator = RecipeGenerator(namespace=args.namespace)
    
    # Generate recipe based on command
    if args.command == "shaped":
        # Parse pattern
        pattern = args.pattern.replace(" ", "").split("|")
        
        # Parse key mappings
        ingredients = {}
        if args.key:
            for mapping in args.key:
                if "=" in mapping:
                    char, item = mapping.split("=", 1)
                    if len(char) == 1:
                        # Handle tags (prefixed with #)
                        if item.startswith("#"):
                            ingredients[char] = [item[1:]]  # Tag format
                        else:
                            ingredients[char] = item
        
        recipe = generator.shaped_crafting(
            result=args.result,
            count=args.count,
            pattern=pattern,
            ingredients=ingredients,
            group=args.group
        )
        filename = args.filename or args.result.split(":")[-1]
    
    elif args.command == "shapeless":
        recipe = generator.shapeless_crafting(
            result=args.result,
            count=args.count,
            ingredients=args.ingredients,
            group=args.group
        )
        filename = args.filename or args.result.split(":")[-1]
    
    elif args.command == "smelting":
        recipe = generator.smelting(
            result=args.result,
            ingredient=args.ingredient,
            experience=args.experience,
            cooking_time=args.cooking_time,
            group=args.group
        )
        filename = args.filename or args.result.split(":")[-1]
    
    elif args.command == "blasting":
        recipe = generator.blasting(
            result=args.result,
            ingredient=args.ingredient,
            experience=args.experience,
            cooking_time=args.cooking_time,
            group=args.group
        )
        filename = args.filename or args.result.split(":")[-1]
    
    elif args.command == "smoking":
        recipe = generator.smoking(
            result=args.result,
            ingredient=args.ingredient,
            experience=args.experience,
            cooking_time=args.cooking_time,
            group=args.group
        )
        filename = args.filename or args.result.split(":")[-1]
    
    elif args.command == "campfire":
        recipe = generator.campfire_cooking(
            result=args.result,
            ingredient=args.ingredient,
            experience=args.experience,
            cooking_time=args.cooking_time,
            group=args.group
        )
        filename = args.filename or args.result.split(":")[-1]
    
    elif args.command == "stonecutting":
        recipe = generator.stonecutting(
            result=args.result,
            count=args.count,
            ingredient=args.ingredient,
            group=args.group
        )
        filename = args.filename or args.result.split(":")[-1]
    
    # Save recipe
    try:
        output_path = generator.save_recipe(recipe, filename, args.output_dir)
        print(f"✓ Recipe saved to {output_path}")
        
        # Print recipe preview
        print("\nRecipe preview:")
        print(json.dumps(recipe, indent=2))
    except Exception as e:
        print(f"✗ Error saving recipe: {e}")
        return 1
    
    return 0


if __name__ == "__main__":
    exit(main())