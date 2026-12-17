#include <stdio.h>
#include "swap.h"

int main(void) {
    int x = 3, y = 7;
    swap(&x, &y);
    if (x != 7 || y != 3) { printf("FAIL: x=%d y=%d\n", x, y); return 1; }
    printf("all tests passed\n");
    return 0;
}
