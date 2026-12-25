#include "WindowGlance.h"

// The arrays in these calls hold window numbers in place of pointers.

CFIndex WindowGlanceOrder(uint32_t *order, CFIndex capacity) {
    CFArrayRef list = CGWindowListCreate(
        kCGWindowListOptionOnScreenOnly | kCGWindowListExcludeDesktopElements, kCGNullWindowID);
    if (list == NULL) return 0;
    CFIndex count = CFArrayGetCount(list);
    for (CFIndex i = 0; i < count && i < capacity; i++) {
        order[i] = (uint32_t)(uintptr_t)CFArrayGetValueAtIndex(list, i);
    }
    CFRelease(list);
    return count;
}

void WindowGlancePlaces(const uint32_t *windows, CFIndex count, WindowGlancePlace *places) {
    for (CFIndex i = 0; i < count; i++) {
        places[i].bounds = CGRectNull;
        places[i].alpha = 0;
        const void *number = (const void *)(uintptr_t)windows[i];
        CFArrayRef one = CFArrayCreate(kCFAllocatorDefault, &number, 1, NULL);
        if (one == NULL) continue;
        CFArrayRef found = CGWindowListCreateDescriptionFromArray(one);
        CFRelease(one);
        if (found == NULL) continue;
        if (CFArrayGetCount(found) > 0) {
            CFDictionaryRef window = CFArrayGetValueAtIndex(found, 0);
            CFDictionaryRef box = CFDictionaryGetValue(window, kCGWindowBounds);
            if (box != NULL && !CGRectMakeWithDictionaryRepresentation(box, &places[i].bounds)) {
                places[i].bounds = CGRectNull;
            }
            CFNumberRef alpha = CFDictionaryGetValue(window, kCGWindowAlpha);
            if (alpha != NULL) CFNumberGetValue(alpha, kCFNumberDoubleType, &places[i].alpha);
        }
        CFRelease(found);
    }
}
