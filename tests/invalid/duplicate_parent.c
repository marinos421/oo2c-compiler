#include <stdio.h>

typedef struct A {
    unsigned char _oo2c_dummy;
} A;



void A__init__0(A *self);

void A__init__0(A *self) {
    (void)self;
    printf("%d\n", 10);
}

typedef struct B {
    unsigned char _oo2c_dummy;
} B;



void B__init__0(B *self);

void B__init__0(B *self) {
    (void)self;
    printf("%d\n", 20);
}

int main(void) {
    printf("%d\n", 10);
    return 0;
}
