#include <stdio.h>
#include "fact.h"

int main(void) {
    if (factorial(0) != 1) { printf("FAIL 0\n"); return 1; }
    if (factorial(5) != 120) { printf("FAIL 5\n"); return 1; }
    if (factorial(20) != 2432902008176640000LL) { printf("FAIL 20: got %lld\n", factorial(20)); return 1; }
    printf("all tests passed\n");
    return 0;
}
