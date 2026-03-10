#!/bin/sh
set -e
set -x 

# Isolated test environment
chmod -R u+w .test-cli || true
rm -rf .test-cli 
mkdir -p .test-cli

export HOME=.test-cli

# Show current version
billcruncher --version 

# Create home directory
billcruncher home create 
billcruncher home show

# Idempotency check (should fail cleanly)
billcruncher home create || true

# Rename home directory
billcruncher home rename bill_deranged
billcruncher home show

# Move home directory
mkdir -p $HOME/alt
billcruncher home move --into $HOME/alt
billcruncher home show

# Projection update (expected no-op with empty state)
billcruncher home update


# Explicitly create bypassing HOME defaults
billcruncher home remove
billcruncher home create --into $HOME/alt --name bill_deranged
billcruncher home show

# Remove home directory
billcruncher home remove
billcruncher home show

# Remove again (should fail cleanly)
billcruncher home remove


# DEV SMOKE TEST — intentionally coarse, non-assertive, disposable
billcruncher home create
billcruncher file process ./data/raw/sample # slow
billcruncher file process ./data/raw/sample # fast
billcruncher home remove

# Reset database and repositories 
billcruncher admin reset --data --force 

# Reset state-root   
billcruncher admin reset --all --force

# Remove state-root
# billcruncher admin remove --force

# Best-effort cleanup of test environment
chmod -R u+w .test-cli
rm -rf .test-cli || true
