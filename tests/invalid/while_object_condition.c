#include <stdio.h>

typedef struct Circle {
    int radius;
} Circle;



void Circle__init__int(Circle *self, int radius);

void Circle__init__int(Circle *self, int radius) {
    self->radius = radius;
}

int main(void) {
    Circle c;
    Circle__init__int(&c, 4);
    while (c > 0) {
        printf("%d\n", 10);
    }
    return 0;
}
