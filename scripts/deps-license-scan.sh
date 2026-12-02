#!/bin/sh
# SPDX-License-Identifier: AGPL-3.0-only
# SPDX-FileCopyrightText: 2026 Ricardo M. P. da Silva
#
# This file is part of FileCrunch.
# See the LICENSE file for the full license details.

set -eu

# ------------------------------------------------------------------------------
# deps-license-scan.sh
#
# Generates the authoritative license inventory for the project's runtime
# dependencies ("main" group in Poetry). The output is written to
# licenses-runtime-deps.csv at the repository root.
#
# This script:
#   - enumerates the runtime dependency closure via `poetry show --only=main`
#   - inspects the installed artifacts using pip-licenses
#   - enforces the project's allowed-license policy
#   - emits a deterministic CSV suitable for version control and review
#
# The resulting file is a compliance artifact, not a runtime asset.
# ------------------------------------------------------------------------------

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
STORED="$SCRIPT_DIR/../licenses-runtime-deps.csv"

ALLOW_ONLY="MIT;BSD-2-Clause;BSD-3-Clause;BSD License;Apache-2.0;PSF-2.0;Zlib;0BSD;CC0-1.0;MPL-2.0"

CURRENT=$(poetry show --only=main --no-ansi | awk '{print $1}')

poetry run pip-licenses \
    -p $CURRENT \
    --allow-only="$ALLOW_ONLY" \
    --partial-match \
    --format=csv \
    > "$STORED"


# ------------------------------------------------------------------------------
# Allowed Licenses — Practical Summary
#
#   License            | Permissions                           | Obligations
#   -------------------|---------------------------------------|-------------------------------
#   MIT                | Use, modify, distribute, commercial   | Keep copyright + license text
#   BSD-2-Clause       | Same as MIT                           | Keep copyright + license text
#   BSD-3-Clause       | Same as BSD-2                         | + No-endorsement clause
#   BSD License        | Generic BSD family                    | Usually attribution required
#   Apache-2.0         | Use, modify, distribute, patent grant | Keep license + NOTICE; patent terms
#   PSF-2.0            | Use, modify, distribute               | Keep license text (MIT-like)
#   Zlib               | Use, modify, distribute               | Don’t misrepresent origin
#   0BSD               | Unlimited use, modification, dist.    | None (public-domain-like)
#   CC0-1.0            | Public-domain dedication              | None
#   MPL-2.0            | Use, modify, distribute               | Share modifications to MPL-covered files
#
# These licenses are permissive or file-level copyleft and compatible with
# closed-source distribution of this project. The scan enforces that all runtime
# dependencies fall within this policy.
# ------------------------------------------------------------------------------
