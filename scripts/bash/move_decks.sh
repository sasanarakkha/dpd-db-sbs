#!/bin/bash

# Exit immediately if a command exits with a non-zero status.
set -e
# Treat unset variables as an error when substituting.
set -u
# Pipestatus: Preserve exit status of the first command in a pipe to fail.
set -o pipefail

# move all decks on the server and GitHub

ASK_PY="$HOME/Documents/dpd-db/tools/ask.py"
ANKI_CSVS_SRC_DIR="$HOME/Documents/dpd-db/temp/anki_csvs"
ANKI_DECKS_DIR="$HOME/Documents/dpd-db/temp/anki_decks"
FILESRV_DEST_BASE_DIR="$HOME/filesrv1/share1/Sharing between users/1 For Everyone/Software/Anki (learning tool)"
TEMP_PUSH_DEST_DIR="$HOME/Documents/sasanarakkha/study-tools/temp-push"

FAILURES=()

# Copies without a header line are made here, so that the source files keep theirs
HEADERLESS_DIR="$(mktemp -d)"
trap 'rm -rf "$HEADERLESS_DIR"' EXIT

# Helper function to copy a single file, ensuring destination directory exists.
# With "no-header" as third argument, the copy has no first line: Anki would import it as a card.
safe_copy_file() {
    local src_file="$1"
    local dest_file="$2"
    local copy_from="$src_file"

    if [ ! -f "$src_file" ]; then
        uv run "$ASK_PY" -p -c yellow "Warning: Source file '$src_file' not found. Skipping copy."
        FAILURES+=("$src_file → $dest_file")
        return 1
    fi
    
    local dest_dir
    dest_dir=$(dirname "$dest_file")
    if [ ! -d "$dest_dir" ]; then
        uv run "$ASK_PY" -p -c red "Error: Destination directory '$dest_dir' does not exist. Stopping."
        exit 1
    fi

    if [ "${3:-}" = "no-header" ]; then
        copy_from="$HEADERLESS_DIR/$(basename "$src_file")"
        if ! tail -n +2 "$src_file" > "$copy_from" || ! touch -r "$src_file" "$copy_from"; then
            uv run "$ASK_PY" -p -c red "Error: Failed to remove the header line of '$src_file'."
            FAILURES+=("$src_file → $dest_file")
            return 1
        fi
    fi

    # Switched to rsync for potentially better handling of metadata with network shares on macOS.
    # The --times flag preserves modification times.
    # --no-perms, --no-owner, --no-group prevent rsync from trying to set these on the destination,
    # which can cause "Operation not permitted" errors on some network shares.
    if ! rsync --times --no-perms --no-owner --no-group "$copy_from" "$dest_file"; then
        uv run "$ASK_PY" -p -c red "Error: Failed to copy '$src_file' to '$dest_file'."
        FAILURES+=("$src_file → $dest_file")
        return 1
    fi
    return 0
}

if [ ! -d "$FILESRV_DEST_BASE_DIR" ]; then
    uv run "$ASK_PY" -p -c red "Error: Fileserver directory not found: $FILESRV_DEST_BASE_DIR. Stopping."
    exit 1
fi

uv run "$ASK_PY" -p "--- Processing CSV files ---"
cd "$ANKI_CSVS_SRC_DIR" || { uv run "$ASK_PY" -p -c red "Error: Could not cd to $ANKI_CSVS_SRC_DIR. Exiting."; exit 1; }

safe_copy_file "anki_patimokkha.csv" "$FILESRV_DEST_BASE_DIR/Pātimokkha Word By Word/patimokkha-word-by-word.csv" no-header || true
safe_copy_file "anki_patimokkha.csv" "$TEMP_PUSH_DEST_DIR/patimokkha-word-by-word.csv" no-header || true
safe_copy_file "anki_dps.csv" "$FILESRV_DEST_BASE_DIR/Пали Словарь Анки/ru-pali-vocab.csv" || true
safe_copy_file "anki_dps.csv" "$TEMP_PUSH_DEST_DIR/ru-pali-vocab.csv" || true
safe_copy_file "anki_sbs.csv" "$FILESRV_DEST_BASE_DIR/SBS Pāli-English Vocab/sbs-pd.csv" || true
safe_copy_file "anki_sbs.csv" "$TEMP_PUSH_DEST_DIR/sbs-pd.csv" || true
safe_copy_file "anki_dhp.csv" "$FILESRV_DEST_BASE_DIR/DHP Vocab/dhp-vocab.csv" || true
safe_copy_file "anki_dhp.csv" "$TEMP_PUSH_DEST_DIR/dhp-vocab.csv" || true
safe_copy_file "anki_parittas.csv" "$FILESRV_DEST_BASE_DIR/Parittas/parittas.csv" || true
safe_copy_file "anki_parittas.csv" "$TEMP_PUSH_DEST_DIR/parittas.csv" || true
safe_copy_file "anki_vibhanga.csv" "$FILESRV_DEST_BASE_DIR/Vibhanga/vibhanga.csv" || true
safe_copy_file "anki_vibhanga.csv" "$TEMP_PUSH_DEST_DIR/vibhanga.csv" || true
safe_copy_file "sbs_rus.csv" "$TEMP_PUSH_DEST_DIR/sbs-rus.csv" || true

uv run "$ASK_PY" -p "--- Processing APKG files ---"
cd "$ANKI_DECKS_DIR" || { uv run "$ASK_PY" -p -c red "Error: Could not cd to $ANKI_DECKS_DIR. Exiting."; exit 1; }

safe_copy_file "pali_patimokkha_word_by_word.apkg" "$FILESRV_DEST_BASE_DIR/Pātimokkha Word By Word/patimokkha-word-by-word.apkg" || true
safe_copy_file "pali_patimokkha_word_by_word.apkg" "$TEMP_PUSH_DEST_DIR/patimokkha-word-by-word.apkg" || true
safe_copy_file "pali_slovar.apkg" "$FILESRV_DEST_BASE_DIR/Пали Словарь Анки/ru-pali-vocab.apkg" || true
safe_copy_file "pali_slovar.apkg" "$TEMP_PUSH_DEST_DIR/ru-pali-vocab.apkg" || true
safe_copy_file "sbs_pali_english_vocab.apkg" "$FILESRV_DEST_BASE_DIR/SBS Pāli-English Vocab/sbs-pali-english-vocab.apkg" || true
safe_copy_file "sbs_pali_english_vocab.apkg" "$TEMP_PUSH_DEST_DIR/sbs-pali-english-vocab.apkg" || true
safe_copy_file "pali_dhp_vocab.apkg" "$FILESRV_DEST_BASE_DIR/DHP vocab/dhp-vocab.apkg" || true
safe_copy_file "pali_dhp_vocab.apkg" "$TEMP_PUSH_DEST_DIR/dhp-vocab.apkg" || true
safe_copy_file "pali_parittas.apkg" "$FILESRV_DEST_BASE_DIR/Parittas/parittas.apkg" || true
safe_copy_file "pali_parittas.apkg" "$TEMP_PUSH_DEST_DIR/parittas.apkg" || true
uv run "$ASK_PY" -p -c yellow "Pātimokkha Learning deck is static and not copied. If it changes, replace patimokkha-learning.apkg in: $TEMP_PUSH_DEST_DIR and in: $FILESRV_DEST_BASE_DIR/Pātimokkha Learning (as pātimokkha learning.apkg)"
safe_copy_file "pali_bhikkhu_vibhanga.apkg" "$FILESRV_DEST_BASE_DIR/Vibhanga/vibhanga.apkg" || true
safe_copy_file "pali_bhikkhu_vibhanga.apkg" "$TEMP_PUSH_DEST_DIR/vibhanga.apkg" || true

if [ ${#FAILURES[@]} -eq 0 ]; then
    uv run "$ASK_PY" -p -c green "All files copied successfully."
else
    uv run "$ASK_PY" -p -c red "The following copies failed:"
    for f in "${FAILURES[@]}"; do
        uv run "$ASK_PY" -p -c red "  - $f"
    done
    exit 1
fi
