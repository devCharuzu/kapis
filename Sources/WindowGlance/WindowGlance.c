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

void WindowGlanceBounds(const uint32_t *windows, CFIndex count, CGRect *bounds) {
    for (CFIndex i = 0; i < count; i++) {
        bounds[i] = CGRectNull;
        const void *number = (const void *)(uintptr_t)windows[i];
        CFArrayRef one = CFArrayCreate(kCFAllocatorDefault, &number, 1, NULL);
        if (one == NULL) continue;
        CFArrayRef found = CGWindowListCreateDescriptionFromArray(one);
        CFRelease(one);
        if (found == NULL) continue;
        if (CFArrayGetCount(found) > 0) {
            CFDictionaryRef box = CFDictionaryGetValue(CFArrayGetValueAtIndex(found, 0), kCGWindowBounds);
            if (box != NULL && !CGRectMakeWithDictionaryRepresentation(box, &bounds[i])) bounds[i] = CGRectNull;
        }
        CFRelease(found);
    }
}
