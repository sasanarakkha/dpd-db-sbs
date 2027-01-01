# scripts/bash/download_pali_classes.sh

Version: 46817e0aca
Kind: change
Summary: A class file that cannot be downloaded no longer overwrites your old copy with an error page, and the script says so instead of "All files downloaded successfully."
Behaviour: different when a download fails: the old file stays if the server answers with an error (a connection that breaks in the middle can still leave half a file), a red message names the link, the other files are still loaded, and the script ends with an error
Live run: run, downloads five zip files into ~/Downloads/Pali_classes, over older copies of the same files
Tested: no, efbd47cff8
Audited by: Claude Opus 5.6 (effort not recorded), 2026-12-31

## What it does
{"file": "scripts/bash/download_pali_classes.sh", "docstring": "", "size_lines": 34, "callers": ["scripts/bash/update_decks.sh"], "in_registry": true, "registry_category": "unique_paths", "has_test": false, "has_entrypoint": false, "imports_from_repo": []}

It downloads the five newest Pāli class files from GitHub into ~/Downloads/Pali_classes. The call in
`update_decks.sh` (lines 79-83) is commented out since commit 1958d6b8f (2026-12-04), so at present
it runs only by hand. It is not suggested for the archive, because the whole step was kept there as
a comment and its second half still exists (`unzip_classes_to_filesrv` in `distribute.py`).

## Proposed changes
- `curl --fail`: when the server answers "not found", curl saves nothing. Now the error page becomes
  the zip file.
- Every failed link gets a red message, and the script ends with exit code 1. Now the green success
  message is printed in any case.
- `cd ... || exit 1`: if the folder cannot be opened, the files do not land in another folder.

## Checks before applying
- `bash -n scripts/bash/download_pali_classes.sh` prints nothing.
- `rg -n 'download_pali_classes\.sh' scripts` shows only the commented line in
  `scripts/bash/update_decks.sh`. If the line is active again, the change still fits: that block does
  not look at the exit code.
- No name is removed or renamed, and no function of another file is newly used.

## Tests
`tests/scripts/bash/test_download_pali_classes.py` (new): runs the download loop, not the script,
against a small web server on this computer: a good link, a missing file, and the five links in the
list. Needs no database, `config.ini` or submodule: add to fork_checks.yml

## Live run
`bash scripts/bash/download_pali_classes.sh`. The duration was not measured; it depends on the
network, which must be reachable. Good result: five "Downloading ..." lines, the green line "All
files downloaded successfully.", and five zip files in ~/Downloads/Pali_classes. The five links were
not tried in the audit. A red line for a link means that this download failed: the file is no longer
in the release, or the network or the server had a fault.

## Not changing
- The fixed path of `ask.py` below the home folder: `move_decks.sh` and `move_class.sh` do the same.
- `website_offline.zip` is downloaded, but `unzip_classes_to_filesrv` does not use it; you may use it by hand.
- `download_dpd.sh` has the same fault in its `curl` line. That is another script.
