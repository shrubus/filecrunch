#!/bin/sh
# SPDX-License-Identifier: AGPL-3.0-only
# SPDX-FileCopyrightText: 2026 Ricardo M. P. da Silva
#
# This file is part of FileCrunch.
# See the LICENSE file for the full license details.

set -e
export HOME=.test-cli
SMOKE_INPUT="$HOME/smoke-input"

SECTION="${1:-all}"

loud() { (printf '\n%80s\n' "" | tr ' ' '-'; set -x; "$@";); }

block() {
    width=80
    msg="    $*    "

    # Compute padding
    msg_len=${#msg}
    lpad=$(( (width - msg_len) / 2 ))
    rpad=$((width - lpad - msg_len))

    # Build padding
    left=$(printf '%*s' "$lpad" "")
    right=$(printf '%*s' "$rpad" "")

    # Print block
    printf '\n\n%s' "$left"| tr ' ' '='
    printf '%s' "$msg"
    printf '%s\n' "$right" | tr ' ' '='
}

show_tree() {
    if command -v tree >/dev/null 2>&1; then
        loud tree -a "$1"
    else
        loud find "$1"
    fi
}

###### Isolated test environment
create_env() {
    echo "\nCreating isolated test environment ..."
    chmod -R u+w .test-cli 2>/dev/null || true
    rm -rf .test-cli
    mkdir -p .test-cli
    echo "Test environment successfully created!\n"
}

###### Best-effort cleanup of test environment
remove_env() {
    echo "\nBest-effort cleanup of test environment..."
    chmod -R u+w .test-cli 2>/dev/null || true 
    rm -rf .test-cli
    echo "Test environment successfully removed!\n"
}

######################################################################
##### TEST FUNCTIONS 

ensure_environment_as_pyproject() {
    ### Ensure environment is consistent with pyproject.toml 
    if [ "${SKIP_POETRY_BOOTSTRAP:-}" = "1" ]; then
        echo "\nSkipping Poetry bootstrap (SKIP_POETRY_BOOTSTRAP=1).\n"
        return 0
    fi
    block "ENSURE POETRY ENVIRONMENT"
    loud poetry lock
    loud poetry sync
}

check_version_flag() {
    create_env
    block "VERSION FLAG"
    loud filecrunch --version
} 

test_data_sample_extraction() {
    block "TEST DATA SAMPLE EXTRACTION"
    create_env

    loud filecrunch data sample --into "$HOME"

    sample_dir="$HOME/filecrunch-sample-bills"
    count=$(find "$sample_dir" -type f -name '*.pdf' | wc -l)
    echo "\nNUMBER OF EXTRACTED SAMPLE FILES $count\n"
    [ "$count" -eq 48 ] || { echo "ERROR: expected 48 sample files, got $count" >&2; exit 1; }
}

test_home_directory_service() {
    block "TEST HOME DIRECTORY SERVICE"
    create_env

    show_tree "$HOME"
    loud filecrunch home create
    show_tree "$HOME"
    if loud filecrunch home create; then
        echo "ERROR: duplicate home create should fail" >&2
        exit 1
    fi
    loud filecrunch home show
    loud filecrunch home rename test_home
    loud filecrunch home show
    mkdir -p "$HOME/alt"
    loud filecrunch home move --into "$HOME/alt"
    loud filecrunch home show
    loud filecrunch home remove
    show_tree "$HOME"
    if loud filecrunch home remove; then
        echo "ERROR: home remove should fail if home does not exist" >&2
        exit 1
    fi
    # Explicitly bypassing HOME defaults
    echo "\nExplicitly bypassing home service defaults.\n"
    loud filecrunch home create --into "$HOME/alt" --name test_home
    show_tree "$HOME"
}

test_data_processing() {
    block "TEST DATA PROCESSING"
    create_env

    ### INGESTION PIPELINE ###

    block "TEST DATA PROCESSING: INGESTION PIPELINE"
    mkdir -p "$SMOKE_INPUT"
    cp data/sample/fake_bills/2024-*.pdf "$SMOKE_INPUT/"
    loud filecrunch --debug file process "$SMOKE_INPUT" # slow
    loud filecrunch file process "$SMOKE_INPUT" # fast

    count=$(find "$(filecrunch admin show --path data)/files" -type f | wc -l)
    echo "\nNUMBER OF PERSISTED FILES $count\n"
    [ "$count" -eq 72 ] || { echo "ERROR: expected 72 files, got $count" >&2; exit 1; }


    ### HOME PROJECTION ###
    block "TEST DATA PROCESSING: HOME PROJECTION"
    filecrunch home create
    loud filecrunch --debug home update

    count=$(find "$(filecrunch home show)" -type f | wc -l)
    echo "\nNUMBER OF PROJECTED FILES $count\n"
    [ "$count" -eq 72 ] || { echo "ERROR: expected 72 files, got $count" >&2; exit 1; }

    ### DATA EXPORTING ###
    block "TEST DATA EXPORTING: TO CSV FILE"
    loud filecrunch data export --to-csv $HOME/invoices.csv
    loud head -n 10 $HOME/invoices.csv

    count=$(($(cat $HOME/invoices.csv | wc -l) -1))
    echo "\nNUMBER OF RECORDS OUTPUT $count\n"
    [ "$count" -eq 72 ] || { echo "ERROR: expected 72 records, got $count" >&2; exit 1; }
}

test_app_paths_reset_and_cleanup() {
    block "TEST ADMIN APP PATH RESET AND CLEAN UP"
    loud filecrunch admin reset --data --force
    loud filecrunch admin reset --log
    loud filecrunch admin reset --config

    loud filecrunch admin remove --force
} 

######################################################################
##### TEST SUITS 

run_all() {
    ensure_environment_as_pyproject
    check_version_flag
    test_data_sample_extraction
    test_home_directory_service
    test_data_processing
    test_app_paths_reset_and_cleanup

    block "SMOKE TEST RUN SUCCESSFULLY"
    remove_env
}

run_data(){
    test_data_processing
    block "DATA PROCESSING TEST RUN SUCCESSFULLY"
    printf "\ntest environment kept at ./.test-cli"
    block ""
    printf "\n"
}

######################################################################
##### RUN MODES 

case "$SECTION" in
    all) run_all ;;
    data) run_data ;;
    *) printf "Unknown section: %s\n" "$SECTION" <&2; exit 2 ;;
esac 

######################################################################
######################################################################
