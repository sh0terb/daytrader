#!/bin/bash

# Trading Bot Start Script

echo "Starting Trading Bot..."

# Check if .env exists
if [ ! -f .env ]; then
    echo "Warning: .env file not found!"
    echo "Please copy .env.example to .env and configure your settings."
    exit 1
fi

# Install dependencies if needed
if [ ! -d node_modules ]; then
    echo "Installing dependencies..."
    npm install
fi

# Start the bot
node bot.js