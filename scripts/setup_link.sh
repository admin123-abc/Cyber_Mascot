#!/bin/bash

SOURCE_DIR="/mnt/windows/AI/Models"
TARGET_DIR="$HOME/.ollama/models"
SETUP_LOG="$HOME/.ollama/setup.log"

echo "=== Cross-System Model Symlink Setup ==="
echo "Source: $SOURCE_DIR"
echo "Target: $TARGET_DIR"

if [ ! -d "$SOURCE_DIR" ]; then
    echo "[ERROR] Source directory not found: $SOURCE_DIR"
    exit 1
fi

mkdir -p "$TARGET_DIR"

model_files=$(find "$SOURCE_DIR" -type f \( -name "*.bin" -o -name "*.gguf" -o -name "*.model" \) 2>/dev/null)

if [ -z "$model_files" ]; then
    echo "[INFO] No model files found in source directory"
    exit 0
fi

linked_count=0
for file in $model_files; do
    filename=$(basename "$file")
    target="$TARGET_DIR/$filename"

    if [ -e "$target" ]; then
        echo "[SKIP] $filename already exists"
    else
        ln -s "$file" "$target" 2>> "$SETUP_LOG"
        if [ $? -eq 0 ]; then
            echo "[LINK] $filename -> $target"
            linked_count=$((linked_count + 1))
        else
            echo "[ERROR] Failed to link $filename"
        fi
    fi
done

echo "=== Setup Complete ==="
echo "Linked: $linked_count model files"
echo "Log: $SETUP_LOG"
