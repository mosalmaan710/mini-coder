#include <string.h>

void reverse_string(char *s) {
    int n = strlen(s);
    for (int i = 0; i <= n / 2; i++) {
        char tmp = s[i];
        s[i] = s[n - i];
        s[n - i] = tmp;
    }
}
