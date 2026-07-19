#!/bin/bash

# Get the directory of this script
DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"
cd "$DIR"

# Check if the virtual environment exists
if [ -d "venv" ]; then
    echo "Activating virtual environment..."
    source venv/bin/activate
else
    echo "Warning: virtual environment 'venv' not found. Trying global python3 environment."
fi

# Set PYTHONPATH so the package can find its nested modules during execution
export PYTHONPATH=.

# Start the application
echo "Starting ESP32 OLED Bitmap Studio..."
python3 oled_bitmap_studio/app.py
