/*
 * Local addition (SmartWatch): keep every Muse reply on the microSD card.
 * Licensed under the Apache License, Version 2.0 (same as the SDK).
 *
 * The UI thread only reads (short, one file); writing happens in a low
 * priority task after the turn has been quiet for 1.5 s, so a reply that
 * arrives in parts is written once. The card is mounted without formatting.
 */
#include "muse_sd_history.h"

#include <dirent.h>
#include <stdio.h>
#include <string.h>
#include <time.h>
#include <sys/stat.h>

#include "esp_heap_caps.h"
#include "esp_log.h"
#include "freertos/FreeRTOS.h"
#include "freertos/semphr.h"
#include "freertos/task.h"
#include "muse_review.h"

#if CONFIG_MUSE_BOARD_WAVESHARE_S3_206
#include "bsp/esp-bsp.h"
#define HAVE_CARD 1
#else
#define HAVE_CARD 0
#endif

#define DIR_PATH "/sdcard/MUSE"
#define QUIET_MS 1500

static const char *TAG = "sd_history";
static SemaphoreHandle_t s_lock;
static TaskHandle_t s_task;
static volatile bool s_mounted;
static volatile int s_count;       /* newest file number */
static volatile int s_live;        /* file the current turn goes to */
static volatile bool s_fresh_pending;

static void path_of(int n, char *out, size_t cap)
{
    snprintf(out, cap, DIR_PATH "/R%07d.TXT", n);
}

static int scan_newest(void)
{
    DIR *d = opendir(DIR_PATH);
    if (!d) return 0;
    int best = 0;
    struct dirent *e;
    while ((e = readdir(d)) != NULL) {
        int n = 0;
        if ((e->d_name[0] == 'R' || e->d_name[0] == 'r') && sscanf(e->d_name + 1, "%7d", &n) == 1 && n > best) best = n;
    }
    closedir(d);
    return best;
}

static bool mount_locked(void)
{
#if HAVE_CARD
    if (s_mounted) return true;
    esp_err_t err = bsp_sdcard_mount();
    if (err != ESP_OK) {
        ESP_LOGW(TAG, "no card (%s)", esp_err_to_name(err));
        return false;
    }
    mkdir(DIR_PATH, 0775);
    s_count = scan_newest();
    s_mounted = true;
    ESP_LOGI(TAG, "card mounted, %d replies kept", s_count);
    return true;
#else
    return false;
#endif
}

static void write_current(char *buf, size_t cap)
{
    muse_review_snapshot_t snap;
    memset(buf, 0, cap);
    muse_review_snapshot(buf, cap, &snap);
    if (!snap.available || !buf[0]) return;

    xSemaphoreTake(s_lock, portMAX_DELAY);
    if (!mount_locked()) {
        xSemaphoreGive(s_lock);
        return;
    }
    if (s_fresh_pending || s_live == 0) {
        s_fresh_pending = false;
        s_live = s_count + 1;
        s_count = s_live;
    }
    char path[48];
    path_of(s_live, path, sizeof(path));
    FILE *f = fopen(path, "w");
    if (f) {
        time_t now = time(NULL);
        struct tm tm;
        if (now > 1700000000 && localtime_r(&now, &tm)) {
            fprintf(f, "%04d-%02d-%02d %02d:%02d\n\n", tm.tm_year + 1900, tm.tm_mon + 1, tm.tm_mday,
                    tm.tm_hour, tm.tm_min);
        }
        fputs(buf, f);
        if (snap.shortened) fputs("...", f);
        fclose(f);
        ESP_LOGI(TAG, "reply %d saved (%u bytes)", s_live, (unsigned)strlen(buf));
    } else {
        ESP_LOGW(TAG, "cannot write %s", path);
    }
    xSemaphoreGive(s_lock);
}

static void writer_task(void *arg)
{
    (void)arg;
    xSemaphoreTake(s_lock, portMAX_DELAY);
    mount_locked();
    xSemaphoreGive(s_lock);
    char *buf = heap_caps_malloc(MUSE_REVIEW_CAP, MALLOC_CAP_SPIRAM | MALLOC_CAP_8BIT);
    if (!buf) {
        ESP_LOGW(TAG, "buffer allocation failed");
        vTaskDelete(NULL);
        return;
    }
    for (;;) {
        ulTaskNotifyTake(pdTRUE, portMAX_DELAY);
        /* wait for the turn to go quiet: every new part restarts the wait */
        while (ulTaskNotifyTake(pdTRUE, pdMS_TO_TICKS(QUIET_MS)) != 0) {
        }
        write_current(buf, MUSE_REVIEW_CAP);
    }
}

void muse_sd_history_start(void)
{
#if HAVE_CARD
    if (s_task) return;
    s_lock = xSemaphoreCreateMutex();
    if (!s_lock) return;
    /* the stack holds FatFs calls; PSRAM is fine for it (no flash writes from this task) */
    if (xTaskCreatePinnedToCoreWithCaps(writer_task, "sd_history", 4096, NULL, 2, &s_task, tskNO_AFFINITY,
                                        MALLOC_CAP_SPIRAM | MALLOC_CAP_8BIT) != pdPASS) {
        s_task = NULL;
        ESP_LOGW(TAG, "task not started");
    }
#endif
}

void muse_sd_history_note(bool fresh)
{
    if (!s_task) return;
    if (fresh) s_fresh_pending = true;
    xTaskNotifyGive(s_task);
}

int muse_sd_history_count(void) { return s_mounted ? s_count : 0; }
int muse_sd_history_live(void) { return s_live; }

bool muse_sd_history_read(int n, char *out, size_t cap)
{
    if (!s_lock || n <= 0 || !out || cap < 2) return false;
    out[0] = '\0';
    if (xSemaphoreTake(s_lock, pdMS_TO_TICKS(500)) != pdTRUE) return false;   /* the writer is busy: try again */
    bool ok = false;
    if (mount_locked()) {
        char path[48];
        path_of(n, path, sizeof(path));
        FILE *f = fopen(path, "r");
        if (f) {
            size_t got = fread(out, 1, cap - 1, f);
            out[got] = '\0';
            fclose(f);
            /* never end in half a UTF-8 character */
            if (got) {
                size_t at = got - 1;
                while (at && ((unsigned char)out[at] & 0xc0) == 0x80) at--;
                unsigned char lead = (unsigned char)out[at];
                size_t need = lead < 0x80 ? 1 : lead < 0xe0 ? 2 : lead < 0xf0 ? 3 : 4;
                if (got - at < need) out[at] = '\0';
            }
            ok = true;
        }
    }
    xSemaphoreGive(s_lock);
    return ok;
}
