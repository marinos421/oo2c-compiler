#include <stdio.h>

typedef struct Circle {
    int radius;
} Circle;



void Circle__init__int(Circle *self, int radius);

void Circle__init__int(Circle *self, int radius) {
    self->radius = radius;
}

typedef struct Box {
    int size;
} Box;



void Box__init__0(Box *self);

void Box__init__0(Box *self) {
    Circle__init__int(&self->size, 4);
}

int main(void) {
    Box b;
    Box__init__0(&b);
    return 0;
}
