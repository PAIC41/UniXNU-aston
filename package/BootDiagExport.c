/*
 * aston macos-build stub.
 *
 * sheng's BootDiagExport.c references diagnostic globals from its display, GPU,
 * touch, audio, camera and power components, none of which this minimal aston
 * stack builds. The Linux v1 build excludes this translation unit; keeping an
 * empty file under the same name preserves build-sheng-source-storage.py's
 * source list and its source-closure checks without pulling those symbols in.
 *
 * The diagnostics it would export are unavailable on this bring-up build.
 */
