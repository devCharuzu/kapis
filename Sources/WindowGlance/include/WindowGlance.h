#ifndef WINDOW_GLANCE_H
#define WINDOW_GLANCE_H

#include <CoreGraphics/CoreGraphics.h>
#include <stdint.h>

CF_ASSUME_NONNULL_BEGIN

/// Writes the numbers of the windows on screen, front to back, and returns how many there are.
/// Writes at most `capacity`. CGWindowListCreate is public, but Swift cannot call it, so this does.
CFIndex WindowGlanceOrder(uint32_t *order, CFIndex capacity);

/// Writes where each window is. A window that is gone gets CGRectNull.
void WindowGlanceBounds(const uint32_t *windows, CFIndex count, CGRect *bounds);

CF_ASSUME_NONNULL_END

#endif
