#include <stdio.h>

typedef struct Child {
    unsigned char _oo2c_dummy;
} Child;



void Child__init__0(Child *self);

void Child__init__0(Child *self) {
    self->x = 10;
}

typedef struct Parent {
    int x;
} Parent;

int Parent_getX(Parent *self);


void Parent__init__0(Parent *self);

void Parent__init__0(Parent *self) {
    self->x = 20;
}

int Parent_getX(Parent *self) {
    return self->x;
}

int main(void) {
    {
        Child c;
        Child__init__0(&c);
        printf("%d\n", Child_getX__inh_0(&c));
    }
    return 0;
}
