#include <stdio.h>

typedef struct A {
    int x;
} A;

int A_getX(A *self);
void A_setX(A *self, int value);


void A__init__0(A *self);

void A__init__0(A *self) {
    self->x = 10;
}

int A_getX(A *self) {
    return self->x;
}

void A_setX(A *self, int value) {
    self->x = value;
}

typedef struct B {
    int x;
    int y;
} B;

int B_getY(B *self);
int B_getXFromB(B *self);

int B_getX__inh_0(B *self);
void B_setX__inh_3_int(B *self, int value);

void B__init__0(B *self);

void B__init__0(B *self) {
    self->x = 10;
    self->y = 20;
}

int B_getY(B *self) {
    return self->y;
}

int B_getXFromB(B *self) {
    return B_getX__inh_0(self);
}

int B_getX__inh_0(B *self) {
    return self->x;
}

void B_setX__inh_3_int(B *self, int value) {
    self->x = value;
}

typedef struct C {
    int x;
    int z;
} C;

int C_getZ(C *self);
int C_getXFromC(C *self);

int C_getX__inh_0(C *self);
void C_setX__inh_3_int(C *self, int value);

void C__init__0(C *self);

void C__init__0(C *self) {
    self->x = 10;
    self->z = 30;
}

int C_getZ(C *self) {
    return self->z;
}

int C_getXFromC(C *self) {
    return C_getX__inh_0(self);
}

int C_getX__inh_0(C *self) {
    return self->x;
}

void C_setX__inh_3_int(C *self, int value) {
    self->x = value;
}

typedef struct D {
    int x;
    int y;
    int z;
    int w;
} D;

int D_getW(D *self);
int D_getY(D *self);

int D_getX__inh_0(D *self);
void D_setX__inh_3_int(D *self, int value);
int D_getXFromB__inh_0(D *self);
int D_getZ__inh_0(D *self);
int D_getXFromC__inh_0(D *self);

void D__init__0(D *self);

void D__init__0(D *self) {
    self->x = 10;
    self->y = 20;
    self->z = 30;
    self->w = 40;
}

int D_getW(D *self) {
    return self->w;
}

int D_getY(D *self) {
    return self->y + 100;
}

int D_getX__inh_0(D *self) {
    return self->x;
}

void D_setX__inh_3_int(D *self, int value) {
    self->x = value;
}

int D_getXFromB__inh_0(D *self) {
    return D_getX__inh_0(self);
}

int D_getZ__inh_0(D *self) {
    return self->z;
}

int D_getXFromC__inh_0(D *self) {
    return D_getX__inh_0(self);
}

int main(void) {
    D d;
    D__init__0(&d);
    printf("%d\n", D_getX__inh_0(&d));
    printf("%d\n", D_getY(&d));
    printf("%d\n", D_getZ__inh_0(&d));
    printf("%d\n", D_getW(&d));
    D_setX__inh_3_int(&d, 50);
    printf("%d\n", D_getX__inh_0(&d));
    printf("%d\n", D_getXFromB__inh_0(&d));
    printf("%d\n", D_getXFromC__inh_0(&d));
    return 0;
}
