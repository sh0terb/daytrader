#!/bin/bash
# Launcher script for Minecraft Recipe Generator

# Check if Python is installed
if ! command -v python3 &> /dev/null; then
    echo "Error: Python 3 is required but not installed."
    echo "Please install Python 3.6 or higher from https://python.org"
    exit 1
fi

# Check if recipe_generator.py exists
if [ ! -f "recipe_generator.py" ]; then
    echo "Error: recipe_generator.py not found."
    echo "Please make sure you're running this from the correct directory."
    exit 1
fi

# Run the generator
python3 recipe_generator.py "$@"