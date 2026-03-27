#!/usr/bin/env python3
"""
Test script for Minecraft Recipe Generator.
Verifies that all recipe types generate valid JSON.
"""

import json
import os
import sys
from pathlib import Path

# Add current directory to path to import recipe_generator
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from recipe_generator import RecipeGenerator


def test_shaped_recipe():
    """Test shaped crafting recipe generation."""
    print("Testing shaped crafting recipe...")
    
    generator = RecipeGenerator(namespace="minecraft")
    
    # Test 1: Basic shaped recipe
    recipe = generator.shaped_crafting(
        result="diamond_sword",
        pattern=[" D ", " D ", " S "],
        ingredients={"D": "diamond", "S": "stick"}
    )
    
    assert recipe["type"] == "minecraft:crafting_shaped"
    assert recipe["pattern"] == [" D ", " D ", " S "]
    assert recipe["key"]["D"]["item"] == "minecraft:diamond"
    assert recipe["result"]["item"] == "minecraft:diamond_sword"
    
    # Test 2: Recipe with tags
    recipe = generator.shaped_crafting(
        result="torch",
        count=4,
        pattern=["C", "S"],
        ingredients={"C": ["coals"], "S": "stick"}
    )
    
    assert recipe["key"]["C"]["tag"] == "minecraft:coals"
    assert recipe["result"]["count"] == 4
    
    print("✓ Shaped crafting tests passed")


def test_shapeless_recipe():
    """Test shapeless crafting recipe generation."""
    print("Testing shapeless crafting recipe...")
    
    generator = RecipeGenerator(namespace="minecraft")
    
    # Test basic shapeless recipe
    recipe = generator.shapeless_crafting(
        result="paper",
        count=3,
        ingredients=["sugar_cane", "sugar_cane", "sugar_cane"]
    )
    
    assert recipe["type"] == "minecraft:crafting_shapeless"
    assert len(recipe["ingredients"]) == 3
    assert recipe["ingredients"][0]["item"] == "minecraft:sugar_cane"
    assert recipe["result"]["count"] == 3
    
    print("✓ Shapeless crafting tests passed")


def test_smelting_recipes():
    """Test all cooking recipe types."""
    print("Testing cooking recipes...")
    
    generator = RecipeGenerator(namespace="minecraft")
    
    # Test smelting
    recipe = generator.smelting(
        result="iron_ingot",
        ingredient="iron_ore",
        experience=0.7
    )
    
    assert recipe["type"] == "minecraft:smelting"
    assert recipe["ingredient"][0]["item"] == "minecraft:iron_ore"
    assert recipe["result"] == "minecraft:iron_ingot"
    assert recipe["experience"] == 0.7
    assert recipe["cookingtime"] == 200
    
    # Test blasting
    recipe = generator.blasting(
        result="gold_ingot",
        ingredient="gold_ore",
        experience=1.0
    )
    
    assert recipe["type"] == "minecraft:blasting"
    assert recipe["cookingtime"] == 100
    
    # Test smoking
    recipe = generator.smoking(
        result="cooked_porkchop",
        ingredient="porkchop",
        experience=0.35
    )
    
    assert recipe["type"] == "minecraft:smoking"
    assert recipe["cookingtime"] == 100
    
    # Test campfire
    recipe = generator.campfire_cooking(
        result="cooked_salmon",
        ingredient="salmon",
        experience=0.35
    )
    
    assert recipe["type"] == "minecraft:campfire_cooking"
    assert recipe["cookingtime"] == 600
    
    print("✓ Cooking recipe tests passed")


def test_stonecutting_recipe():
    """Test stonecutting recipe generation."""
    print("Testing stonecutting recipe...")
    
    generator = RecipeGenerator(namespace="minecraft")
    
    recipe = generator.stonecutting(
        result="stone_bricks",
        count=4,
        ingredient="stone"
    )
    
    assert recipe["type"] == "minecraft:stonecutting"
    assert recipe["ingredient"][0]["item"] == "minecraft:stone"
    assert recipe["result"] == "minecraft:stone_bricks"
    assert recipe["count"] == 4
    
    print("✓ Stonecutting tests passed")


def test_custom_namespace():
    """Test custom namespace support."""
    print("Testing custom namespace...")
    
    generator = RecipeGenerator(namespace="custom")
    
    recipe = generator.shaped_crafting(
        result="ruby_block",
        pattern=["RRR", "RRR", "RRR"],
        ingredients={"R": "ruby"}
    )
    
    assert recipe["key"]["R"]["item"] == "custom:ruby"
    assert recipe["result"]["item"] == "custom:ruby_block"
    
    print("✓ Custom namespace tests passed")


def test_file_saving():
    """Test recipe file saving."""
    print("Testing file saving...")
    
    generator = RecipeGenerator(namespace="minecraft")
    
    # Create test recipe
    recipe = generator.shaped_crafting(
        result="test_item",
        pattern=["A"],
        ingredients={"A": "stone"}
    )
    
    # Save to file
    test_dir = "test_output"
    generator.save_recipe(recipe, "test_recipe", test_dir)
    
    # Verify file exists and is valid JSON
    file_path = Path(test_dir) / "test_recipe.json"
    assert file_path.exists(), "Recipe file was not created"
    
    with open(file_path) as f:
        loaded_recipe = json.load(f)
    
    assert loaded_recipe == recipe, "Saved recipe doesn't match original"
    
    # Cleanup
    import shutil
    if Path(test_dir).exists():
        shutil.rmtree(test_dir)
    
    print("✓ File saving tests passed")


def test_cli_parsing():
    """Test CLI argument parsing."""
    print("Testing CLI parsing...")
    
    import subprocess
    import tempfile
    
    # Test help command
    result = subprocess.run(
        [sys.executable, "recipe_generator.py", "--help"],
        capture_output=True,
        text=True
    )
    
    assert result.returncode == 0, "Help command failed"
    assert "Generate Minecraft recipes" in result.stdout
    
    # Test shaped recipe via CLI
    with tempfile.TemporaryDirectory() as tmpdir:
        result = subprocess.run([
            sys.executable, "recipe_generator.py",
            "shaped",
            "--result", "test_sword",
            "--pattern", "A|B",
            "--key", "A=stone", "B=stick",
            "--output-dir", tmpdir,
            "--filename", "cli_test"
        ], capture_output=True, text=True)
        
        assert result.returncode == 0, f"CLI command failed: {result.stderr}"
        
        # Check file was created
        output_file = Path(tmpdir) / "cli_test.json"
        assert output_file.exists(), "CLI did not create output file"
        
        # Verify content
        with open(output_file) as f:
            recipe = json.load(f)
        
        assert recipe["result"]["item"] == "minecraft:test_sword"
        assert recipe["pattern"] == ["A", "B"]
    
    print("✓ CLI parsing tests passed")


def run_all_tests():
    """Run all test functions."""
    print("="*60)
    print("MINECRAFT RECIPE GENERATOR - TEST SUITE")
    print("="*60)
    
    tests = [
        test_shaped_recipe,
        test_shapeless_recipe,
        test_smelting_recipes,
        test_stonecutting_recipe,
        test_custom_namespace,
        test_file_saving,
        test_cli_parsing
    ]
    
    passed = 0
    failed = 0
    
    for test in tests:
        try:
            test()
            passed += 1
        except Exception as e:
            print(f"✗ {test.__name__} failed: {e}")
            failed += 1
            import traceback
            traceback.print_exc()
    
    print("\n" + "="*60)
    print(f"TEST RESULTS: {passed} passed, {failed} failed")
    print("="*60)
    
    if failed > 0:
        sys.exit(1)
    else:
        print("\n✓ All tests passed! The recipe generator is working correctly.")
        sys.exit(0)


if __name__ == "__main__":
    run_all_tests()