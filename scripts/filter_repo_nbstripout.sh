#!/bin/bash
# SPDX-License-Identifier: AGPL-3.0-only
# SPDX-FileCopyrightText: 2026 Ricardo M. P. da Silva
#
# This file is part of FileCrunch.
# See the LICENSE file for the full license details.

# install dev dependencies: 
#
#	 $ poetry add --group dev git-filter-repo@^2.47.0 nbstripout@^0.8.2 
#

# git-filter-repo requires: 
#    git ≥ 2.36.0
#    python3 ≥ 3.6

# Filter by file info 
#
#	$ git filter-repo --file-info-callback BODY
#
# 	This command builds a python function equivalent to: 
#	    def file_info_callback(filename, mode, blob_id, value) 
#		    BODY 
#	
#	Example: 
#  
#	    def file_info_callback(filename, mode, blob_id, value) 
#	    	if do_nothing: 
#	    		return (filename, mode, blob_id)
#	    	if delete_file: 
#	    		return (None, mode, blob_id) 

git-filter-repo \
--force \
--file-info-callback '
try:
    if filename.endswith(b".ipynb"):
        print(f"\nProcessing {filename.decode()}")

        import copy
        import nbformat
        from nbstripout import strip_output

        # Get the file contents using the blob_id
        contents = value.get_contents_by_identifier(blob_id)
        nb = nbformat.reads(
            contents.decode("utf-8"), as_version=nbformat.NO_CONVERT
        )
        nb_original = copy.deepcopy(nb)
        # Customize parameters as needed:
        nb_stripped = strip_output(
            nb,
            keep_output=False,
            keep_count=False,
            keep_id=True,
            extra_keys=[
                "metadata.signature",
                "metadata.widgets",
                "cell.metadata.collapsed",
                "cell.metadata.ExecuteTime",
                "cell.metadata.execution",
                "cell.metadata.heading_collapsed",
                "cell.metadata.hidden",
                "cell.metadata.scrolled",
            ],
            drop_empty_cells=False,
            drop_tagged_cells=[],
            strip_init_cells=False,
            max_size=0,
        )

        if nb_original != nb_stripped:
            # Convert cleaned notebook back to bytes
            new_contents = nbformat.writes(nb_stripped).encode("utf-8")

            print(
                f"  → Cleaned {filename.decode()}: {len(contents)} → {len(new_contents)} bytes"
            )

            new_blob_id = value.insert_file_with_contents(new_contents)
            return (filename, mode, new_blob_id)
        else:
            print(f"  → No changes needed for {filename.decode()}")
except Exception as e:
    print(f"Error processing {filename.decode()}: {e}")
    import traceback

    traceback.print_exc()
    # Return unchanged file on error
    return (filename, mode, blob_id)
# Return unchanged file if it is not a notebook
return (filename, mode, blob_id)
'