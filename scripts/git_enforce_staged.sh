#!/bin/sh
# SPDX-License-Identifier: AGPL-3.0-only
# SPDX-FileCopyrightText: 2026 Ricardo M. P. da Silva
#
# This file is part of FileCrunch.
# See the LICENSE file for the full license details.

# Abort commit if there are unstaged changes in the working tree.

# List files that differ between working tree and index
unstaged="$(git diff --name-only)"

if [ -n "$unstaged" ]; then
    echo "ERROR: Unstaged changes detected:"
    echo "$unstaged"
    echo
    echo "Please stage all changes before committing."
    exit 1
fi

exit 0
