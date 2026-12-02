#include <stdio.h>

typedef struct A {
    int x;
} A;

int A_getX(A *self);

void A__init__0(A *self);

void A__init__0(A *self) {
    self->x = 10;
}

int A_getX(A *self) {
    return self->x;
}

typedef struct B {
    int y;
} B;

int B_getY(B *self);

void B__init__0(B *self);

void B__init__0(B *self) {
    self->y = 20;
}

int B_getY(B *self) {
    return self->y;
}

typedef struct C {
    int x;
    int y;
} C;


void C__init__0(C *self);

void C__init__0(C *self) {
    self->x = 10;
    self->y = 20;
}

int C_getX__inh_0(C *self) {
    return self->x;
}

int C_getY__inh_0(C *self) {
    return self->y;
}

int main(void) {
    C c;
    C__init__0(&c);
    printf("%d\n", C_getX__inh_0(&c));
    printf("%d\n", C_getY__inh_0(&c));
    return 0;
}
