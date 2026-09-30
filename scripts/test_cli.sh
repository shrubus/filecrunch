#!/bin/sh

set -e
export HOME=.test-cli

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
    chmod -R u+w .test-cli
    rm -rf .test-cli
    echo "Test environment successfully removed!\n"
}



######################################################################
######################################################################


###### Ensure environment is consistent with pyproject.toml 
block "ENSURE POETRY ENVIRONMENT"
loud poetry lock 
loud poetry sync 


###### VERSION
create_env

block "VERSION"
loud billcruncher --version


###### TEST HOME DIRECTORY SERVICE ######
remove_env
create_env

block "TEST HOME DIRECTORY SERVICE"
loud tree -a $HOME
loud billcruncher home create 
loud tree -a $HOME
loud billcruncher home create # Idempotency
loud billcruncher home show
loud billcruncher home rename bill_deranged
loud billcruncher home show
mkdir -p $HOME/alt
loud billcruncher home move --into $HOME/alt
loud billcruncher home show
loud billcruncher home remove
loud tree -a $HOME
loud billcruncher home remove # Idempotency
# Explicitly bypassing HOME defaults
echo "\nExplicitly bypassing home service defaults.\n"
loud billcruncher home create --into $HOME/alt --name bill_deranged
loud tree -a $HOME

###### TEST DATA PROCESSING ######
block "TEST DATA PROCESSING"
remove_env
create_env

### TEST DATA PROCESSING: INGESTION PIPELINE ###

block "TEST DATA PROCESSING: INGESTION PIPELINE"
loud billcruncher --debug file process ./data/raw/sample # slow
loud billcruncher file process ./data/raw/sample # fast

count=$(find "$(billcruncher admin show --path data)/files" -type f | wc -l)
echo "\nNUMBER OF PERSISTED FILES $count\n"
[ "$count" -eq 72 ] || { echo "ERROR: expected 72 files, got $count" >&2; exit 1; }


### TEST DATA PROCESSING: HOME PROJECTION ###
block "TEST DATA PROCESSING: HOME PROJECTION"
billcruncher home create 
loud billcruncher --debug home update

count=$(find "$(billcruncher home show)" -type f | wc -l)
echo "\nNUMBER OF PROJECTED FILES $count\n"
[ "$count" -eq 72 ] || { echo "ERROR: expected 72 files, got $count" >&2; exit 1; }

###### TEST DATA PROCESSING: ADMIN STATE-ROOT RESET AND CLEAN UP ######
block "TEST ADMIN STATE-ROOT RESET AND CLEAN UP"
loud billcruncher admin reset --data --force 
loud billcruncher admin reset --all --force

loud billcruncher admin remove --force

######################################################################
block "SMOKE TEST RUN SUCCESSFULLY"
remove_env
######################################################################
######################################################################
