#!/bin/bash
# YT-Downloader Source Code Uninstaller (For Linux/Mac)

echo "====================================="
echo "   YT-Downloader Uninstaller"
echo "====================================="
echo

# Get the directory where the script is located
DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"

echo "This will permanently delete the application source code and settings located at:"
echo "$DIR"
echo
read -p "Are you sure you want to proceed? (Y/N): " -n 1 -r
echo

if [[ $REPLY =~ ^[Yy]$ ]]; then
    echo
    echo "Removing files..."
    
    # Remove config file explicitly just in case it's stored somewhere else in the future
    rm -f "$DIR/config.json"
    
    # Step out of the directory to allow deletion
    cd ..
    
    # Delete the application folder completely
    rm -rf "$DIR"
    
    echo "✅ YT-Downloader has been successfully uninstalled from this computer."
else
    echo
    echo "❌ Uninstallation aborted. No files were removed."
fi
