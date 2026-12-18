// SPDX-License-Identifier: GPL-3.0-or-later
// Experiment: log raw per-finger trackpad readings so pulse-analyze.py can look
// for a fingertip pulse. Not part of the app, not a medical device.
//
// Reads contact frames from Apple's private MultitouchSupport framework, loaded
// with dlopen so this file builds as plain C. The MTTouch layout below matches
// OpenMultitouchSupport (MIT, github.com/kyome22/OpenMultitouchSupport), which
// TrackWeight also uses to read trackpad pressure.
#define _DEFAULT_SOURCE  // usleep, clock_gettime under -std=c11 (Linux test build)
#include <dlfcn.h>
#include <signal.h>
#include <stdatomic.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
#include <unistd.h>

typedef struct { float x, y; } MTPoint;
typedef struct { MTPoint position, velocity; } MTVector;
typedef struct {
    int frame;
    double timestamp;
    int identifier, state, fingerId, handId;
    MTVector normalized;
    float total;      // summed capacitance
    float pressure;   // force reading (Force Touch trackpads)
    float angle, majorAxis, minorAxis;
    MTVector absolute;
    int field14, field15;
    float density;    // capacitance per area
} MTTouch;

typedef void *MTDeviceRef;
typedef void (*FrameCallback)(MTDeviceRef, MTTouch *, int, double, int);

static struct {
    MTDeviceRef (*createDefault)(void);
    void *(*createList)(void);
    int (*start)(MTDeviceRef, int);
    int (*stop)(MTDeviceRef);
    void (*reg)(MTDeviceRef, FrameCallback);
    void (*unreg)(MTDeviceRef, FrameCallback);
    _Bool (*isBuiltIn)(MTDeviceRef);
    int (*familyID)(MTDeviceRef, int *);
    long (*arrayCount)(void *);
    void *(*arrayAt)(void *, long);
    int32_t (*runLoop)(const void *, double, unsigned char);
    const void **defaultMode;
} mt;

static FILE *out;
static double t0 = -1;
static _Atomic double lastT;
static atomic_long samples, frames, multiFrames;
static _Atomic float lastPressure, lastTotal;
static volatile sig_atomic_t interrupted;

static void onFrame(MTDeviceRef dev, MTTouch *touches, int count, double timestamp, int frame) {
    (void)dev;
    if (t0 < 0) t0 = timestamp;
    atomic_fetch_add(&frames, 1);
    if (count > 1) atomic_fetch_add(&multiFrames, 1);
    for (int i = 0; i < count; i++) {
        MTTouch *t = &touches[i];
        if (t->state != 4) continue;  // 4 = touching
        fprintf(out, "%.6f,%d,%d,%d,%.5f,%.5f,%.6f,%.6f,%.6f,%.6f,%.6f\n",
                timestamp - t0, frame, count, t->identifier,
                t->normalized.position.x, t->normalized.position.y,
                t->total, t->pressure, t->density, t->majorAxis, t->minorAxis);
        atomic_fetch_add(&samples, 1);
        atomic_store(&lastT, timestamp - t0);
        atomic_store(&lastPressure, t->pressure);
        atomic_store(&lastTotal, t->total);
        break;  // first touching finger only
    }
}

static void onSignal(int s) { (void)s; interrupted = 1; }

static void *sym(void *lib, const char *name, int required) {
    void *p = dlsym(lib, name);
    if (!p && required) { fprintf(stderr, "Missing symbol %s\n", name); exit(2); }
    return p;
}

static int load(void) {
    // PULSE_FAKE_MT / PULSE_FAKE_CF let tests swap in a fake library (see test-pulse.sh).
    const char *msPath = getenv("PULSE_FAKE_MT"), *cfPath = getenv("PULSE_FAKE_CF");
    void *ms = dlopen(msPath ? msPath : "/System/Library/PrivateFrameworks/MultitouchSupport.framework/MultitouchSupport", RTLD_NOW);
    void *cf = dlopen(cfPath ? cfPath : "/System/Library/Frameworks/CoreFoundation.framework/CoreFoundation", RTLD_NOW);
    if (!ms || !cf) { fprintf(stderr, "Could not load MultitouchSupport (macOS only): %s\n", dlerror()); return 0; }
    *(void **)&mt.createDefault = sym(ms, "MTDeviceCreateDefault", 1);
    *(void **)&mt.createList = sym(ms, "MTDeviceCreateList", 1);
    *(void **)&mt.start = sym(ms, "MTDeviceStart", 1);
    *(void **)&mt.stop = sym(ms, "MTDeviceStop", 1);
    *(void **)&mt.reg = sym(ms, "MTRegisterContactFrameCallback", 1);
    *(void **)&mt.unreg = sym(ms, "MTUnregisterContactFrameCallback", 1);
    *(void **)&mt.isBuiltIn = sym(ms, "MTDeviceIsBuiltIn", 0);
    *(void **)&mt.familyID = sym(ms, "MTDeviceGetFamilyID", 0);
    *(void **)&mt.arrayCount = sym(cf, "CFArrayGetCount", 1);
    *(void **)&mt.arrayAt = sym(cf, "CFArrayGetValueAtIndex", 1);
    *(void **)&mt.runLoop = sym(cf, "CFRunLoopRunInMode", 1);
    mt.defaultMode = sym(cf, "kCFRunLoopDefaultMode", 1);
    return 1;
}

static void describe(long i, MTDeviceRef d) {
    int family = -1;
    if (mt.familyID) mt.familyID(d, &family);
    const char *kind = mt.isBuiltIn ? (mt.isBuiltIn(d) ? "built-in" : "external") : "?";
    printf("  [%ld] %s, family %d\n", i, kind, family);
}

static void usage(void) {
    puts("Usage: pulse-record [--seconds N] [--out FILE.csv] [--device N] [--list] [--metronome BPM]\n"
         "Rest one fingertip still and lightly on the trackpad, then keep it there.");
}

int main(int argc, char **argv) {
    double seconds = 30, bpm = 0;
    long device = -1;
    int listOnly = 0;
    const char *path = NULL;
    for (int i = 1; i < argc; i++) {
        const char *a = argv[i], *v = i + 1 < argc ? argv[i + 1] : NULL;
        if (!strcmp(a, "--list")) listOnly = 1;
        else if (!strcmp(a, "--seconds") && v) seconds = atof(argv[++i]);
        else if (!strcmp(a, "--out") && v) path = argv[++i];
        else if (!strcmp(a, "--device") && v) device = atol(argv[++i]);
        else if (!strcmp(a, "--metronome") && v) bpm = atof(argv[++i]);
        else { usage(); return 64; }
    }
    if (seconds <= 0 || seconds > 600 || bpm < 0 || bpm > 240) { usage(); return 64; }
    setbuf(stdout, NULL);
    if (!load()) return 2;

    void *list = mt.createList();
    long n = list ? mt.arrayCount(list) : 0;
    printf("Trackpads found: %ld\n", n);
    for (long i = 0; i < n; i++) describe(i, mt.arrayAt(list, i));
    if (listOnly) return 0;
    if (device >= n) { fprintf(stderr, "No device %ld\n", device); return 2; }
    MTDeviceRef dev = device >= 0 ? mt.arrayAt(list, device) : mt.createDefault();
    if (!dev) { fputs("No trackpad available\n", stderr); return 2; }
    printf("Using %s\n", device >= 0 ? "the device above" : "the default trackpad");

    char fallback[128];
    if (!path) {
        time_t now = time(NULL);
        strftime(fallback, sizeof fallback, "pulse-%Y%m%d-%H%M%S.csv", localtime(&now));
        path = fallback;
    }
    out = fopen(path, "w");
    if (!out) { perror(path); return 2; }
    fprintf(out, "# metronome_bpm=%g\n", bpm);
    fputs("t,frame,touches,id,x,y,total,pressure,density,major,minor\n", out);

    signal(SIGINT, onSignal);
    printf("Recording %.0f s to %s. Keep one finger still. Ctrl-C stops early.\n", seconds, path);
    if (bpm > 0) printf("Metronome %.0f BPM: press a little harder on each tick.\n", bpm);
    mt.reg(dev, onFrame);
    mt.start(dev, 0);

    struct timespec start, now;
    clock_gettime(CLOCK_MONOTONIC, &start);
    double elapsed = 0, nextReport = 1, nextTick = 0;
    while (!interrupted && elapsed < seconds) {
        if (mt.runLoop(*mt.defaultMode, 0.02, 0) == 1) usleep(20000);  // 1 = no run loop sources
        clock_gettime(CLOCK_MONOTONIC, &now);
        elapsed = (now.tv_sec - start.tv_sec) + (now.tv_nsec - start.tv_nsec) / 1e9;
        if (bpm > 0 && elapsed >= nextTick) { printf("\a  tick\n"); nextTick += 60.0 / bpm; }
        if (elapsed >= nextReport) {
            printf("%3.0fs  samples %-6ld pressure %-8.3f total %.3f\n", elapsed,
                   atomic_load(&samples), atomic_load(&lastPressure), atomic_load(&lastTotal));
            nextReport += 1;
        }
    }
    mt.unreg(dev, onFrame);
    mt.stop(dev);
    usleep(100000);
    fclose(out);

    long s = atomic_load(&samples), f = atomic_load(&frames);
    double span = atomic_load(&lastT), rate = span > 0 ? (s - 1) / span : 0;  // from the trackpad's own clock
    printf("\nDone: %ld samples over %.1f s = %.1f samples/s (%ld frames, %ld with 2+ fingers)\n",
           s, span, rate, f, atomic_load(&multiFrames));
    if (!s) puts("No touches arrived. Is a finger on the trackpad? If yes, macOS may be blocking Terminal: try "
                 "System Settings > Privacy & Security > Input Monitoring.");
    printf("Saved %s\n", path);
    return s ? 0 : 1;
}
