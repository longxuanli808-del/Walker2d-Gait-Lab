# Previous analyses

The notes here describe diagnosis and design before the new comparison. The two scripts preserve the calculations with local paths in place of the original data access wrappers. They refer to separate, trusted earlier archives. They do not run during verification of Phase 4E.11.

Run python3 -B joints11.py PATH_TO_4E10_ARCHIVE PATH_TO_4E7_ARCHIVE with NumPy for the stance table and joint diagnosis under analysis/rebuilt/. Both archive paths should contain the original training and results folders.

Run python3 -B audit.py PATH_TO_4E10_ARCHIVE PATH_TO_4E7_ARCHIVE to print component totals as JSON. This optional replay uses the earlier simulation dependencies and imports their training code. It checks exact pose agreement and may need the original system and library versions.
