#!/bin/bash

echo "========================================"
echo "   Study Grind RPG - Starting..."
echo "========================================"
echo

# Check if Python 3 is installed
if ! command -v python3 &> /dev/null; then
    echo "ERROR: Python 3 is not installed!"
    echo
    echo "Please install Python 3.7 or higher:"
    echo "  macOS: brew install python3"
    echo "  Ubuntu/Debian: sudo apt-get install python3 python3-pip"
    echo "  Fedora: sudo dnf install python3 python3-pip"
    echo
    read -p "Press Enter to exit..."
    exit 1
fi

# Install requirements if needed
echo "Checking dependencies..."
python3 -m pip install -q -r requirements.txt

echo
echo "Starting game..."
echo

# Run the game
python3 study_grind_rpg.py

# If game exits with error, pause so user can see message
if [ $? -ne 0 ]; then
    echo
    echo "Game exited with an error."
    read -p "Press Enter to exit..."
fi
