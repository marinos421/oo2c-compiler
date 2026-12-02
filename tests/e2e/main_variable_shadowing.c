#include <stdio.h>

int main(void) {
    int x;
    {
        int x;
        x = 20;
        printf("%d\n", x);
    }
    return 0;
}
