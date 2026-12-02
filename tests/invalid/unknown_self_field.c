#include <stdio.h>

typedef struct Circle {
    int radius;
} Circle;



void Circle__init__int(Circle *self, int radius);

void Circle__init__int(Circle *self, int radius) {
    self->diameter = radius;
}

int main(void) {
    Circle c;
    Circle__init__int(&c, 4);
    return 0;
}
