#include <stdio.h>
#include <string.h>
void reverse_string(char *s);

static int check(const char *in, const char *want) {
    char buf[64];
    strcpy(buf, in);
    reverse_string(buf);
    if (strcmp(buf, want) != 0) { printf("FAIL: '%s' -> '%s', want '%s'\n", in, buf, want); return 1; }
    return 0;
}

int main(void) {
    int bad = 0;
    bad += check("abc", "cba");
    bad += check("abcd", "dcba");
    bad += check("a", "a");
    bad += check("", "");
    if (bad) return 1;
    printf("all tests passed\n");
    return 0;
}
