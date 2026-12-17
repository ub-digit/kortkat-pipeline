#!/bin/bash

# --- Configuration ---
SOURCE_DIR="/Users/xkumag/dev/kat-57-pipeline/jobs"
DEST_DIR="/Users/xkumag/dev/kat-57-pipeline/jobs/phase1_verification_gemini_test_marc_only_errors/post-process"

# Put your filenames here inside the parentheses, separated by spaces.
# Wrap each name in quotes.
TARGET_FILES=(
    "002_00411.json"
    "007_00437.json"
    "026_00594.json"
    "029_00465.json"
    "046_00185.json"
    "059_00495.json"
    "062_00162.json"
    "064_00276.json"
    "065_00555.json"
    "069_00649.json"
    "070_00208.json"
    "071_00514.json"
    "079_00512.json"
    "081_00120.json"
    "083_00198.json"
    "083_00203.json"
    "086_00159.json"
    "103_00262.json"
    "103_00433.json"
    "104_00041.json"
    "106_00406.json"
    "129_00518.json"
    "137_00506.json"
    "139_00301.json"
    "173_00313.json"
    "175_00209.json"
    "191_00190.json"
    "194_00250.json"
    "195_00258.json"
    "200_00505.json"
)
# ---------------------

mkdir -p "$DEST_DIR"
echo "Starting search for ${#TARGET_FILES[@]} files..."

# Use -path to find 'post-process' ONLY inside 'phase1_extraction_batch*' directories
find "$SOURCE_DIR" -type d -path "*/phase1_extraction_batch*/post-process" | while read -r post_dir; do
    
    # Loop through our hardcoded array of filenames
    for fname in "${TARGET_FILES[@]}"; do
        
        target_file="$post_dir/${fname}"
        
        if [[ -f "$target_file" ]]; then
            cp "$target_file" "$DEST_DIR/"
            echo "Copied: $target_file"
        fi
    done
done

echo "Done!"