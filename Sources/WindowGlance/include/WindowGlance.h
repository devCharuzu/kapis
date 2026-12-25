#ifndef WINDOW_GLANCE_H
#define WINDOW_GLANCE_H

#include <CoreGraphics/CoreGraphics.h>
#include <stdint.h>

CF_ASSUME_NONNULL_BEGIN

/// Writes the numbers of the windows on screen, front to back, and returns how many there are.
/// Writes at most `capacity`. CGWindowListCreate is public, but Swift cannot call it, so this does.
CFIndex WindowGlanceOrder(uint32_t *order, CFIndex capacity);

typedef struct {
    CGRect bounds;
    double alpha;
} WindowGlancePlace;

/// Writes where each window is, and how solid. A window that is gone gets CGRectNull and 0.
void WindowGlancePlaces(const uint32_t *windows, CFIndex count, WindowGlancePlace *places);

CF_ASSUME_NONNULL_END

#endif
