/*
 * Local addition (SmartWatch): keep every Muse reply on the microSD card and
 * let the Latest reply screen step back through them.
 * Files: /sdcard/MUSE/R0000001.TXT, one per chat turn (8.3 names).
 * Licensed under the Apache License, Version 2.0 (same as the SDK).
 */
#pragma once

#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

/* Starts the writer task, which mounts the card (never formats it). */
void muse_sd_history_start(void);
/* A reply was stored in RAM (muse_review); fresh = first part of a new turn. */
void muse_sd_history_note(bool fresh);
/* Newest file number on the card (0: none or no card). */
int muse_sd_history_count(void);
/* File number the live (in-RAM) reply is written to, 0 if none this boot. */
int muse_sd_history_live(void);
/* Reads file n into out (NUL-terminated). false if missing or no card. */
bool muse_sd_history_read(int n, char *out, size_t cap);

#ifdef __cplusplus
}
#endif
