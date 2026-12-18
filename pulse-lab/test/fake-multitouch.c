// SPDX-License-Identifier: GPL-3.0-or-later
// Test double for MultitouchSupport + the few CoreFoundation calls pulse-record uses.
// Feeds one resting finger whose readings carry an 80 BPM "pulse" plus noise,
// at 100 frames per fake second, played 10x faster than real time.
#define _DEFAULT_SOURCE  // usleep, M_PI under -std=c11
#include <math.h>
#include <pthread.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>

typedef struct { float x, y; } MTPoint;
typedef struct { MTPoint position, velocity; } MTVector;
typedef struct {
    int frame; double timestamp; int identifier, state, fingerId, handId;
    MTVector normalized; float total, pressure, angle, majorAxis, minorAxis;
    MTVector absolute; int field14, field15; float density;
} MTTouch;
typedef void (*FrameCallback)(void *, MTTouch *, int, double, int);

static int device = 1;
static void *list[1] = {&device};
static FrameCallback callback;
static volatile int running;
static pthread_t thread;
const void *kCFRunLoopDefaultMode = "fake";

static double noise(void) { return (rand() / (double)RAND_MAX - 0.5) * 2; }

static void *feed(void *arg) {
    (void)arg;
    srand(7);
    for (int frame = 0; running; frame++) {
        double t = 1000 + frame / 100.0, p = 2 * M_PI * 80 / 60 * t;
        double beat = sin(p) + 0.4 * sin(2 * p + 0.8);
        MTTouch touch = {0};
        touch.frame = frame; touch.timestamp = t; touch.identifier = 3; touch.state = 4;
        touch.normalized.position.x = 0.5f; touch.normalized.position.y = 0.4f;
        touch.total = (float)(0.8 + 0.004 * beat + 0.006 * noise());
        touch.pressure = (float)(40 + 0.3 * sin(t / 4) + 0.02 * noise());  // no pulse here
        touch.density = (float)(0.3 + 0.002 * noise());
        touch.majorAxis = 9; touch.minorAxis = 8;
        if (callback) callback(&device, &touch, 1, t, frame);
        usleep(1000);
    }
    return NULL;
}

void *MTDeviceCreateList(void) { return list; }
void *MTDeviceCreateDefault(void) { return &device; }
_Bool MTDeviceIsBuiltIn(void *d) { (void)d; return 1; }
int MTDeviceGetFamilyID(void *d, int *id) { (void)d; *id = 999; return 0; }
void MTRegisterContactFrameCallback(void *d, FrameCallback f) { (void)d; callback = f; }
void MTUnregisterContactFrameCallback(void *d, FrameCallback f) { (void)d; (void)f; callback = NULL; }
int MTDeviceStart(void *d, int mode) { (void)d; (void)mode; running = 1; return pthread_create(&thread, NULL, feed, NULL); }
int MTDeviceStop(void *d) { (void)d; running = 0; return pthread_join(thread, NULL); }
long CFArrayGetCount(void *a) { (void)a; return 1; }
void *CFArrayGetValueAtIndex(void *a, long i) { return ((void **)a)[i]; }
int CFRunLoopRunInMode(const void *mode, double seconds, unsigned char once) {
    (void)mode; (void)seconds; (void)once;
    return 1;  // "finished": no sources, like a plain command-line tool
}
