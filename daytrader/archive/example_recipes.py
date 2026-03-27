#!/usr/bin/env python3
"""
Example recipes using the Minecraft Recipe Generator.
This script generates a variety of example recipes to demonstrate the tool.
"""

from recipe_generator import RecipeGenerator
import json
from pathlib import Path


def create_example_recipes():
    """Generate a collection of example recipes."""
    
    generator = RecipeGenerator(namespace="minecraft")
    output_dir = "example_recipes"
    
    print("Generating example recipes...")
    
    # Example 1: Basic Tools
    print("\n1. Creating basic tool recipes...")
    
    # Wooden Pickaxe
    recipe = generator.shaped_crafting(
        result="wooden_pickaxe",
        pattern=["WWW", " S ", " S "],
        ingredients={"W": "oak_planks", "S": "stick"},
        group="pickaxes"
    )
    generator.save_recipe(recipe, "wooden_pickaxe", output_dir)
    
    # Stone Sword
    recipe = generator.shaped_crafting(
        result="stone_sword",
        pattern=[" S ", " S ", " W "],
        ingredients={"S": "cobblestone", "W": "stick"},
        group="swords"
    )
    generator.save_recipe(recipe, "stone_sword", output_dir)
    
    # Example 2: Using Tags
    print("\n2. Creating recipes with tags...")
    
    # Torch (uses #coals tag)
    recipe = generator.shaped_crafting(
        result="torch",
        count=4,
        pattern=["C", "S"],
        ingredients={"C": ["coals"], "S": "stick"}
    )
    generator.save_recipe(recipe, "torch_from_coals", output_dir)
    
    # Chest (uses #planks tag)
    recipe = generator.shaped_crafting(
        result="chest",
        pattern=["PPP", "P P", "PPP"],
        ingredients={"P": ["planks"]}
    )
    generator.save_recipe(recipe, "chest", output_dir)
    
    # Example 3: Shapeless Recipes
    print("\n3. Creating shapeless recipes...")
    
    # Paper
    recipe = generator.shapeless_crafting(
        result="paper",
        count=3,
        ingredients=["sugar_cane", "sugar_cane", "sugar_cane"]
    )
    generator.save_recipe(recipe, "paper", output_dir)
    
    # Mushroom Stew
    recipe = generator.shapeless_crafting(
        result="mushroom_stew",
        ingredients=["red_mushroom", "brown_mushroom", "bowl"]
    )
    generator.save_recipe(recipe, "mushroom_stew", output_dir)
    
    # Example 4: Smelting Recipes
    print("\n4. Creating smelting recipes...")
    
    # Iron Ingot
    recipe = generator.smelting(
        result="iron_ingot",
        ingredient="iron_ore",
        experience=0.7
    )
    generator.save_recipe(recipe, "iron_ingot_from_smelting", output_dir)
    
    # Glass
    recipe = generator.smelting(
        result="glass",
        ingredient="sand",
        experience=0.1
    )
    generator.save_recipe(recipe, "glass", output_dir)
    
    # Blast Furnace recipes (faster smelting)
    recipe = generator.blasting(
        result="gold_ingot",
        ingredient="gold_ore",
        experience=1.0
    )
    generator.save_recipe(recipe, "gold_ingot_from_blasting", output_dir)
    
    # Example 5: Food Recipes
    print("\n5. Creating food recipes...")
    
    # Bread
    recipe = generator.shapeless_crafting(
        result="bread",
        ingredients=["wheat", "wheat", "wheat"]
    )
    generator.save_recipe(recipe, "bread", output_dir)
    
    # Cooked Porkchop (smoking - faster than furnace)
    recipe = generator.smoking(
        result="cooked_porkchop",
        ingredient="porkchop",
        experience=0.35
    )
    generator.save_recipe(recipe, "cooked_porkchop", output_dir)
    
    # Campfish
    recipe = generator.campfire_cooking(
        result="cooked_salmon",
        ingredient="salmon",
        experience=0.35
    )
    generator.save_recipe(recipe, "cooked_salmon_from_campfire", output_dir)
    
    # Example 6: Stonecutting
    print("\n6. Creating stonecutting recipes...")
    
    # Stone Bricks from Stone
    recipe = generator.stonecutting(
        result="stone_bricks",
        count=4,
        ingredient="stone"
    )
    generator.save_recipe(recipe, "stone_bricks_from_stone", output_dir)
    
    # Quartz Pillar from Quartz Block
    recipe = generator.stonecutting(
        result="quartz_pillar",
        ingredient="quartz_block"
    )
    generator.save_recipe(recipe, "quartz_pillar", output_dir)
    
    # Example 7: Advanced Recipes
    print("\n7. Creating advanced recipes...")
    
    # Enchantment Table
    recipe = generator.shaped_crafting(
        result="enchanting_table",
        pattern=[" B ", "DOD", "OOO"],
        ingredients={"B": "book", "D": "diamond", "O": "obsidian"}
    )
    generator.save_recipe(recipe, "enchanting_table", output_dir)
    
    # Cake (complex shapeless)
    recipe = generator.shapeless_crafting(
        result="cake",
        ingredients=[
            "milk_bucket",
            "milk_bucket",
            "milk_bucket",
            "sugar",
            "egg",
            "wheat",
            "wheat",
            "wheat",
            "sugar"
        ]
    )
    generator.save_recipe(recipe, "cake", output_dir)
    
    # Example 8: Custom Namespace Example
    print("\n8. Creating custom namespace example...")
    
    custom_generator = RecipeGenerator(namespace="custom")
    
    # Custom item recipe
    recipe = custom_generator.shaped_crafting(
        result="ruby_sword",
        pattern=[" R ", " R ", " S "],
        ingredients={"R": "ruby", "S": "stick"}
    )
    generator.save_recipe(recipe, "ruby_sword", f"{output_dir}/custom")
    
    print(f"\n✓ All example recipes generated in '{output_dir}/' directory!")
    print(f"✓ Total recipes created: 16")
    
    # Create a summary file
    summary = {
        "generated_recipes": [
            "wooden_pickaxe",
            "stone_sword", 
            "torch_from_coals",
            "chest",
            "paper",
            "mushroom_stew",
            "iron_ingot_from_smelting",
            "glass",
            "gold_ingot_from_blasting",
            "bread",
            "cooked_porkchop",
            "cooked_salmon_from_campfire",
            "stone_bricks_from_stone",
            "quartz_pillar",
            "enchanting_table",
            "cake",
            "ruby_sword"
        ],
        "recipe_types": {
            "shaped": 6,
            "shapeless": 4,
            "smelting": 2,
            "blasting": 1,
            "smoking": 1,
            "campfire": 1,
            "stonecutting": 2
        }
    }
    
    with open(f"{output_dir}/summary.json", "w") as f:
        json.dump(summary, f, indent=2)
    
    print(f"✓ Summary saved to '{output_dir}/summary.json'")


def demo_cli_commands():
    """Show example CLI commands."""
    print("\n" + "="*60)
    print("EXAMPLE CLI COMMANDS")
    print("="*60)
    
    examples = [
        {
            "name": "Diamond Sword",
            "command": 'python recipe_generator.py shaped --result diamond_sword --pattern " D | D | S " --key D=diamond S=stick'
        },
        {
            "name": "Torch (using coal tag)",
            "command": 'python recipe_generator.py shaped --result torch --count 4 --pattern "C|S" --key C=#coals S=stick'
        },
        {
            "name": "Shapeless Paper",
            "command": 'python recipe_generator.py shapeless --result paper --count 3 --ingredients sugar_cane sugar_cane sugar_cane'
        },
        {
            "name": "Smelt Iron Ore",
            "command": 'python recipe_generator.py smelting --result iron_ingot --ingredient iron_ore --experience 0.7'
        },
        {
            "name": "Smoke Porkchop",
            "command": 'python recipe_generator.py smoking --result cooked_porkchop --ingredient porkchop --experience 0.35'
        },
        {
            "name": "Stonecutting Bricks",
            "command": 'python recipe_generator.py stonecutting --result stone_bricks --count 4 --ingredient stone'
        }
    ]
    
    for i, example in enumerate(examples, 1):
        print(f"\n{i}. {example['name']}")
        print(f"   {example['command']}")
    
    print("\n" + "="*60)


if __name__ == "__main__":
    import sys
    
    if len(sys.argv) > 1 and sys.argv[1] == "--demo":
        demo_cli_commands()
    else:
        create_example_recipes()
        print("\nRun 'python example_recipes.py --demo' to see CLI command examples")