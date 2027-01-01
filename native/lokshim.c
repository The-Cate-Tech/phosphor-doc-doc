/* SPDX-License-Identifier: GPL-3.0-or-later
 * Copyright (C) 2026 Dennis Godowsky
 *
 * lokshim: a small flat C interface over LibreOfficeKit, so that Phosphor Docs'
 * Python code never has to know the layout of LibreOffice's C structs. It is compiled
 * against the headers of the exact LibreOffice version that Phosphor Docs bundles
 * (native/include/LibreOfficeKit, MPL-2.0), which is what keeps the two in step.
 *
 * Threading: LibreOffice calls back on its own thread. The shim does no work there;
 * it copies each callback into a locked queue, and the user interface thread drains
 * that queue on a timer. Python is therefore never entered from a foreign thread.
 */
#define LOK_USE_UNSTABLE_API
#include <LibreOfficeKit/LibreOfficeKitInit.h>
#include <LibreOfficeKit/LibreOfficeKit.h>
#include <pthread.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>

/* LibreOfficeKitEnums.h cannot be included from C (its unstable-API part is C++), so the one
 * value needed from it is repeated here. It is part of the engine's stable interface. */
#define PDD_FEATURE_DOCUMENT_PASSWORD    (1ULL << 0)
#define PDD_FEATURE_PART_IN_INVALIDATION (1ULL << 2)
#define PDD_CALLBACK_COMMAND_RESULT              16
#define PDD_CALLBACK_DOCUMENT_PASSWORD           20
#define PDD_CALLBACK_DOCUMENT_PASSWORD_TO_MODIFY 21

#define QUEUE_MAX 8192

typedef struct { int type; char *payload; } Event;   /* payload is malloc'd, or NULL */

static LibreOfficeKit *g_office;
static Event g_queue[QUEUE_MAX];
static int g_count;
static pthread_mutex_t g_lock = PTHREAD_MUTEX_INITIALIZER;
static pthread_cond_t g_reported = PTHREAD_COND_INITIALIZER;
static unsigned g_reports;                 /* commands that have reported themselves done */

/* A copy of the whole payload on one line. Whole, because a long selection or a right-click
 * menu runs to kilobytes; one line, because pdd_drain hands events over as lines and the
 * right-click menu is pretty-printed JSON (where a line break is only ever layout). */
static char *one_line(const char *s)
{
    char *copy = strdup(s ? s : "");
    for (char *c = copy; c && *c; c++)
        if (*c == '\n' || *c == '\r') *c = ' ';
    return copy;
}

/* Passwords. While a protected file loads, the engine asks for its password through the office
 * callback and waits. The answer has to be given from inside that callback, so the caller hands
 * the password over first (pdd_load) and asks afterwards whether one was wanted
 * (pdd_password_state): 0 not asked, 1 needed or wrong, 2 opened read-only because only the
 * password to change the file is missing. */
static const char *g_password;
static int g_password_tries;
static int g_password_state;

static void on_office_event(int type, const char *payload, void *data)
{
    (void)data;
    if (type != PDD_CALLBACK_DOCUMENT_PASSWORD && type != PDD_CALLBACK_DOCUMENT_PASSWORD_TO_MODIFY)
        return;
    const char *answer = (g_password && g_password_tries++ == 0) ? g_password : NULL;
    if (!answer) g_password_state = type == PDD_CALLBACK_DOCUMENT_PASSWORD ? 1 : 2;
    /* A second question means the first answer was wrong; NULL gives up and ends the load. */
    g_office->pClass->setDocumentPassword(g_office, payload, answer);
}

int pdd_password_state(void) { return g_password_state; }

static void on_event(int type, const char *payload, void *data)
{
    (void)data;
    pthread_mutex_lock(&g_lock);
    if (type == PDD_CALLBACK_COMMAND_RESULT) {      /* only pdd_settle asks for these */
        g_reports++;
        pthread_cond_broadcast(&g_reported);
        pthread_mutex_unlock(&g_lock);
        return;
    }
    if (g_count >= QUEUE_MAX) {
        /* Queue full: collapse to one "repaint everything" so nothing is lost. */
        for (int i = 0; i < g_count; i++) free(g_queue[i].payload);
        g_count = 0;
        type = 0; /* LOK_CALLBACK_INVALIDATE_TILES */
        payload = "EMPTY";
    }
    g_queue[g_count].type = type;
    g_queue[g_count].payload = one_line(payload);
    g_count++;
    pthread_mutex_unlock(&g_lock);
}

/* Start the engine. install_path is LibreOffice's "program" directory; profile_url is a
 * file:// URL of a private profile directory, so the user's own LibreOffice is untouched. */
int pdd_init(const char *install_path, const char *profile_url)
{
    if (g_office) return 1;
    g_office = lok_init_2(install_path, profile_url);
    if (!g_office) return 0;
    /* Report changed areas per document part. Without this the engine files its change
     * reports under "all parts" but its record of what has been painted under part 0, the
     * two never match, and it reports nothing: the page would never refresh as you type.
     * (desktop/source/lib/init.cxx, CallbackFlushHandler::libreOfficeKitViewInvalidateTilesCallback) */
    g_office->pClass->setOptionalFeatures(g_office, PDD_FEATURE_PART_IN_INVALIDATION | PDD_FEATURE_DOCUMENT_PASSWORD);
    g_office->pClass->registerCallback(g_office, on_office_event, NULL);
    return 1;
}

const char *pdd_error(void)
{
    static char buf[1024];
    buf[0] = 0;
    if (g_office) {
        char *e = g_office->pClass->getError(g_office);
        if (e) { snprintf(buf, sizeof buf, "%s", e); g_office->pClass->freeError(e); }
    }
    return buf;
}

void *pdd_load(const char *url, const char *options, const char *password)
{
    if (!g_office) return NULL;
    g_password = password; g_password_tries = 0; g_password_state = 0;
    LibreOfficeKitDocument *doc = g_office->pClass->documentLoadWithOptions(g_office, url, options);
    g_password = NULL;
    if (!doc) return NULL;
    doc->pClass->initializeForRendering(doc, "{}");
    doc->pClass->registerCallback(doc, on_event, NULL);
    return doc;
}

/* The engine keeps one "current view" for the whole process and opens dialogs only for it.
 * Opening or closing any other document changes it, so the caller sets it back. */
int pdd_view(void *d)
{
    LibreOfficeKitDocument *doc = d;
    return doc->pClass->getView(doc);
}

void pdd_set_view(void *d, int view)
{
    LibreOfficeKitDocument *doc = d;
    doc->pClass->setView(doc, view);
}

void pdd_close(void *d)
{
    LibreOfficeKitDocument *doc = d;
    if (doc) doc->pClass->destroy(doc);
}

void pdd_size(void *d, long *w, long *h)
{
    LibreOfficeKitDocument *doc = d;
    doc->pClass->getDocumentSize(doc, w, h);
}

/* Bring the engine's keyboard focus into this document and wait until it is there.
 *
 * The engine's PDF writer uses whatever window has the focus, and crashes if that window
 * belonged to a document that has since been closed. Focus moves with key events, which the
 * engine works through on its own thread, in order. So: press Shift alone (it types nothing),
 * then run a command that reports when it is done; once the report is in, so is the focus.
 * Gives up after three seconds. Returns 1 if the report came. */
int pdd_settle(void *d)
{
    LibreOfficeKitDocument *doc = d;
    struct timespec until;
    pthread_mutex_lock(&g_lock);
    unsigned before = g_reports;
    pthread_mutex_unlock(&g_lock);
    doc->pClass->postKeyEvent(doc, 0, 0, 4096);
    doc->pClass->postKeyEvent(doc, 1, 0, 4096);
    doc->pClass->postUnoCommand(doc, ".uno:StatusBarVisible", NULL, 1);
    clock_gettime(CLOCK_REALTIME, &until);
    until.tv_sec += 3;
    pthread_mutex_lock(&g_lock);
    int rc = 0;
    while (g_reports == before && rc == 0) rc = pthread_cond_timedwait(&g_reported, &g_lock, &until);
    int ok = g_reports != before;
    pthread_mutex_unlock(&g_lock);
    return ok;
}

/* 0 text, 1 spreadsheet, 2 presentation, 3 drawing, 4 other. Phosphor Docs only works with 0. */
int pdd_type(void *d)
{
    LibreOfficeKitDocument *doc = d;
    return doc->pClass->getDocumentType(doc);
}

/* Text from an input method (an emoji picker, a compose key, Chinese, Japanese or Korean input).
 * kind 0: this is the text so far, shown in the document while it is being put together;
 * kind 2: it is final. Key events can't carry this: each holds one 16-bit unit, and an emoji
 * needs two. */
void pdd_text_input(void *d, int kind, const char *text)
{
    LibreOfficeKitDocument *doc = d;
    doc->pClass->postWindowExtTextInputEvent(doc, 0, kind, text ? text : "");
}

/* 0 = RGBA, 1 = BGRA (premultiplied), as LibreOffice reports it. */
int pdd_tile_mode(void *d)
{
    LibreOfficeKitDocument *doc = d;
    return doc->pClass->getTileMode(doc);
}

/* Paint the document rectangle (x, y, w, h in twips) into a px_w x px_h pixel buffer. */
void pdd_paint(void *d, unsigned char *buf, int px_w, int px_h, int x, int y, int w, int h)
{
    LibreOfficeKitDocument *doc = d;
    /* paintPartTile, not paintTile: only this call tells the engine which areas the
     * interface is showing, and it only reports changes inside those areas. */
    doc->pClass->paintPartTile(doc, buf, doc->pClass->getPart(doc), 0, px_w, px_h, x, y, w, h);
}

void pdd_key(void *d, int type, int char_code, int key_code)
{
    LibreOfficeKitDocument *doc = d;
    doc->pClass->postKeyEvent(doc, type, char_code, key_code);
}

void pdd_mouse(void *d, int type, int x, int y, int count, int buttons, int modifier)
{
    LibreOfficeKitDocument *doc = d;
    doc->pClass->postMouseEvent(doc, type, x, y, count, buttons, modifier);
}

void pdd_uno(void *d, const char *command, const char *args_json)
{
    LibreOfficeKitDocument *doc = d;
    doc->pClass->postUnoCommand(doc, command, args_json, 0);
}

/* Returns a malloc'd JSON string, or NULL. Free with pdd_free. */
char *pdd_values(void *d, const char *command)
{
    LibreOfficeKitDocument *doc = d;
    return doc->pClass->getCommandValues(doc, command);
}

char *pdd_page_rects(void *d)
{
    LibreOfficeKitDocument *doc = d;
    return doc->pClass->getPartPageRectangles(doc);
}

/* The current selection as the given MIME type ("text/plain;charset=utf-8", "text/html").
 * Returns a malloc'd string, or NULL. Free with pdd_free. */
char *pdd_selection(void *d, const char *mime)
{
    LibreOfficeKitDocument *doc = d;
    char *used = NULL;
    char *text = doc->pClass->getTextSelection(doc, mime, &used);
    free(used);
    return text;
}

int pdd_paste(void *d, const char *mime, const char *data, size_t size)
{
    LibreOfficeKitDocument *doc = d;
    return doc->pClass->paste(doc, mime, data, size);
}

/* Answer a dialog the engine described (see ui/dialogs.py). args is a flat JSON object. */
void pdd_dialog(void *d, unsigned long long window, const char *args)
{
    LibreOfficeKitDocument *doc = d;
    doc->pClass->sendDialogEvent(doc, window, args);
}

/* Drag a handle of the selected picture or shape: type 0 press, 1 release, 2... see setGraphicSelection. */
void pdd_graphic(void *d, int type, int x, int y)
{
    LibreOfficeKitDocument *doc = d;
    doc->pClass->setGraphicSelection(doc, type, x, y);
}

void pdd_free(char *p) { free(p); }

int pdd_save_as(void *d, const char *url, const char *format, const char *options)
{
    LibreOfficeKitDocument *doc = d;
    return doc->pClass->saveAs(doc, url, format, options);
}

void pdd_visible_area(void *d, int x, int y, int w, int h)
{
    LibreOfficeKitDocument *doc = d;
    doc->pClass->setClientVisibleArea(doc, x, y, w, h);
}

/* Copy queued callbacks out as "type\tpayload\n" lines. Returns bytes written. */
int pdd_drain(char *out, int out_size)
{
    int used = 0;
    pthread_mutex_lock(&g_lock);
    int i = 0;
    for (; i < g_count; i++) {
        const char *payload = g_queue[i].payload ? g_queue[i].payload : "";
        int n = snprintf(out + used, out_size - used, "%d\t%s\n", g_queue[i].type, payload);
        if (n < 0 || n >= out_size - used) {
            if (used) break;        /* no room left: the rest waits for the next call */
            n = 0;                  /* bigger than the whole buffer: drop it, or it would block the queue */
        }
        used += n;
        free(g_queue[i].payload);
    }
    if (i < g_count) memmove(g_queue, g_queue + i, (size_t)(g_count - i) * sizeof(Event));
    g_count -= i;
    pthread_mutex_unlock(&g_lock);
    if (used < out_size) out[used] = 0;
    return used;
}

