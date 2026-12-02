#include <stdio.h>

typedef struct Circle {
    int radius;
} Circle;

int Circle_getDiameter(Circle *self);


void Circle__init__int(Circle *self, int radius);

void Circle__init__int(Circle *self, int radius) {
    self->radius = radius;
}

int Circle_getDiameter(Circle *self) {
    return self->diameter;
}

int main(void) {
    Circle c;
    Circle__init__int(&c, 4);
    printf("%d\n", Circle_getDiameter(&c));
    return 0;
}
