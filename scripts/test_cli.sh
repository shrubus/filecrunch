#!/bin/sh

set -e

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
echo "\nCreating isolated test environment ..."
chmod -R u+w .test-cli 2>/dev/null || true
rm -rf .test-cli
mkdir -p .test-cli
export HOME=.test-cli



######################################################################
######################################################################

###### VERSION
block "VERSION"
loud billcruncher --version

###### TEST HOME DIRECTORY SERVICE ######
block "TEST HOME DIRECTORY SERVICE"
loud billcruncher home create 
loud billcruncher home create # Idempotency
loud billcruncher home show
loud billcruncher home rename bill_deranged
loud billcruncher home show
mkdir -p $HOME/alt
loud billcruncher home move --into $HOME/alt
loud billcruncher home show
loud billcruncher home remove
loud billcruncher home remove # Idempotency
# Explicitly bypassing HOME defaults
echo "\nExplicitly bypassing home service defaults.\n"
loud billcruncher home create --into $HOME/alt --name bill_deranged
billcruncher home remove

###### TEST INGESTION PIPELINE ######
block "TEST INGESTION PIPELINE"
loud billcruncher file process ./data/raw/sample # slow
loud billcruncher file process ./data/raw/sample # fast

###### TEST HOME PROJECTION ######
block "TEST HOME PROJECTION"
billcruncher home create 
loud billcruncher home update; echo

count=$(find "$(billcruncher home show)" -type f | wc -l)
echo "NUMBER OF PROJECTED FILES $count\n" 
[ "$count" -eq 72 ] || { echo "ERROR: expected 72 files, got $count" >&2; exit 1; }
tree -d "$(billcruncher home show)"
billcruncher home remove 

###### TEST ADMIN STATE-ROOT RESET AND CLEAN UP ######
block "TEST ADMIN STATE-ROOT RESET AND CLEAN UP"
loud billcruncher admin reset --data --force 
loud billcruncher admin reset --all --force

loud billcruncher admin remove --force

######################################################################
block "SMOKE TEST RUN SUCCESSFULLY"

######################################################################
######################################################################



###### Best-effort cleanup of test environment
echo "\nBest-effort cleanup of test environment..."
chmod -R u+w .test-cli
rm -rf .test-cli
echo "Test environment successfully removed!\n"