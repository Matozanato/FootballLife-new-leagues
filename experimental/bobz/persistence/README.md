# Restoring a 128-team cup after a career reload

Powered by FL ModStudio. BobZ96 competition extensions to FL Mod Studio by Matozanato and contributors. Retain the upstream notices and license terms.

The production routines in [cup_store.h](cup_store.h) come from the Brazilian cup and competition engine headers in a later development snapshot. The two upper-tier regulation identifiers are now host macros. The two timeline checks were lifted from the knockout and four-team group ticks into separate functions. The host supplies the live registry and directory functions. No production field, previous edition list or save is included.

## Try the reload

Copy the two C source files into an empty writable scratch folder. From an x64 Visual Studio Developer PowerShell in that folder run

    cl /nologo /std:c11 /W3 test_store.c
    .\test_store.exe

The test creates an exclusive scratch directory under the current directory and removes its own files on success. It exercises actual Windows file reads, writes, timestamps and directory scans. It supplies synthetic league records, the opening field and a simulated timeline change. No game is required. Expected output begins with PASS. Never point the test at a save directory.

## Use in a host

1. Include the header once in a Windows translation unit with the contracts shown in [test_store.c](test_store.c). Replace the matching definitions in a full host to avoid duplicates. CUP_UPPER_RID and CUP_LOWER_RID select two 20-team leagues. The original profile expects sixteen six-team groups as well. Adapt the membership checks and version your files if you change this shape.
2. Supply get_rec, rec_count and rec_clubs from your actual registry. The persistent identifier occupies the upper 18 bits of each reference. brcup_pyramid sorts the identifiers within each regulation and folds them with the regulation key. Reordering rows leaves the fingerprint unchanged. Incomplete or invalid membership returns zero.
3. At season close, populate a zero-initialized brcup_edition_t with version 1, destination year, the destination pyramid fingerprint, 128 distinct eligible IDs and their corresponding ranks. Validate the qualification rules before saving. Persist the following handoff only after the write succeeds.

        if (!brcup_save_edition(&edition)) return 0;
        brcup_handoff = edition;
        brcup_handoff_timeline = g_timeline;

4. Call brcup_begin_season(year, day) before consulting cached state. Increment the host timeline when loading another save, even if the year and day match. Run sd_check_timeline and cq_check_timeline before the normal daily early returns. The original tick functions also have daily guards, so a same-day callback can still defer rebuilding. Check the actual round records before creating new ones.
5. Supply brcup_saved_opening from the saved first round. Return true only with all 36 distinct persistent IDs available. When brcup_earned does not hold the requested edition, call brcup_restore_edition(year). Only consume brcup_earned on result 1. A result of -1 means the prerequisites are unavailable. Retry once membership and directory resolution are ready. A zero means no readable matching candidate. A failed call does not clear a previously selected structure.

## File selection and limitations

The filename contains the year, pyramid fingerprint and edition digest. On Windows x64 the record stores version, year, two arrays of 128 unsigned 32-bit words and a 64-bit fingerprint. An additional 64-bit digest covers the fingerprint, year, ordered IDs and ranks. The writer flushes a temporary file before moving it into place. Re-saving an identical field refreshes its timestamp. The digest detects accidental changes and provides no authentication.

- **PERSIST-01.** Older yearly guards could skip rebuilding after loading an earlier save in the same process. The later code resets the cached round markers on a timeline change. The test verifies the reset. Actual save-load detection and reconstruction of playable rounds still require a native replay.
- **PERSIST-02.** A matching one-use handoff takes priority. Otherwise the reader validates candidate contents, filters by the saved opening when available and takes the latest matching write. Two equal timestamps can depend on enumeration order. Copying files may change times, and matching membership alone does not identify a career. Keep saves and sidecars together in isolated profiles. A missing file cannot reconstruct earned qualification. The original host can consider a reference field after checking saved evidence. That fallback and its private data are excluded here.
- Earlier reports described these as open defects. A later integration record reports both changes installed and awaiting native retest. The source excerpt and offline checks do not establish equivalence to an installed binary. This package covers cup fields, not the regional sidecar, all career state or the game save itself.
