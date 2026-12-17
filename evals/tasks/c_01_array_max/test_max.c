#include <stdio.h>
int array_max(int arr[], int n);

int main(void) {
    int a[] = {3, 9, 2};
    int b[] = {-5, -2, -8};
    if (array_max(a, 3) != 9)  { printf("FAIL a\n"); return 1; }
    if (array_max(b, 3) != -2) { printf("FAIL b\n"); return 1; }
    printf("all tests passed\n");
    return 0;
}
