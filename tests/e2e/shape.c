#include <stdio.h>

typedef struct Shape {
    int x;
    int y;
    int color;
} Shape;

void Shape_move__ov_3_int_3_int(Shape *self, int dx, int dy);
void Shape_move__ov_3_int(Shape *self, int dx);
void Shape_set_x(Shape *self, int x);
int Shape_get_x(Shape *self);


void Shape__init__int_int(Shape *self, int x, int y);

void Shape__init__int_int(Shape *self, int x, int y) {
    self->x = x;
    self->y = y;
}

void Shape__init__int_int_int(Shape *self, int x, int y, int color);

void Shape__init__int_int_int(Shape *self, int x, int y, int color) {
    self->x = x;
    self->y = y;
    self->color = color;
}

void Shape_move__ov_3_int_3_int(Shape *self, int dx, int dy) {
    self->x = self->x + dx;
    self->y = self->y + dy;
}

void Shape_move__ov_3_int(Shape *self, int dx) {
    self->x = self->x + dx;
}

void Shape_set_x(Shape *self, int x) {
    self->x = x;
}

int Shape_get_x(Shape *self) {
    return self->x;
}

typedef struct Circle {
    int x;
    int y;
    int color;
    int radius;
} Circle;

int Circle_get_radius(Circle *self);
int Circle_area(Circle *self);

void Circle_move__inh_3_int_3_int(Circle *self, int dx, int dy);
void Circle_move__inh_3_int(Circle *self, int dx);
void Circle_set_x__inh_3_int(Circle *self, int x);
int Circle_get_x__inh_0(Circle *self);

void Circle__init__int(Circle *self, int radius);

void Circle__init__int(Circle *self, int radius) {
    self->radius = radius;
}

void Circle__init__int_int_int_int(Circle *self, int x, int y, int color, int radius);

void Circle__init__int_int_int_int(Circle *self, int x, int y, int color, int radius) {
    self->x = x;
    self->y = y;
    self->color = color;
    self->radius = radius;
}

int Circle_get_radius(Circle *self) {
    return self->radius;
}

int Circle_area(Circle *self) {
    int int_pi;
    int_pi = 3;
    return int_pi * self->radius * self->radius;
}

void Circle_move__inh_3_int_3_int(Circle *self, int dx, int dy) {
    self->x = self->x + dx;
    self->y = self->y + dy;
}

void Circle_move__inh_3_int(Circle *self, int dx) {
    self->x = self->x + dx;
}

void Circle_set_x__inh_3_int(Circle *self, int x) {
    self->x = x;
}

int Circle_get_x__inh_0(Circle *self) {
    return self->x;
}

typedef struct Square {
    int x;
    int y;
    int color;
    int side;
} Square;

int Square_get_side(Square *self);
int Square_area(Square *self);

void Square_move__inh_3_int_3_int(Square *self, int dx, int dy);
void Square_move__inh_3_int(Square *self, int dx);
void Square_set_x__inh_3_int(Square *self, int x);
int Square_get_x__inh_0(Square *self);

void Square__init__int(Square *self, int side);

void Square__init__int(Square *self, int side) {
    self->side = side;
}

int Square_get_side(Square *self) {
    return self->side;
}

int Square_area(Square *self) {
    return self->side * self->side;
}

void Square_move__inh_3_int_3_int(Square *self, int dx, int dy) {
    self->x = self->x + dx;
    self->y = self->y + dy;
}

void Square_move__inh_3_int(Square *self, int dx) {
    self->x = self->x + dx;
}

void Square_set_x__inh_3_int(Square *self, int x) {
    self->x = x;
}

int Square_get_x__inh_0(Square *self) {
    return self->x;
}

typedef struct SquareWithCirclesOnCorners {
    int x;
    int y;
    int color;
    int side;
    int radius;
} SquareWithCirclesOnCorners;

int SquareWithCirclesOnCorners_area(SquareWithCirclesOnCorners *self);

void SquareWithCirclesOnCorners_move__inh_3_int_3_int(SquareWithCirclesOnCorners *self, int dx, int dy);
void SquareWithCirclesOnCorners_move__inh_3_int(SquareWithCirclesOnCorners *self, int dx);
void SquareWithCirclesOnCorners_set_x__inh_3_int(SquareWithCirclesOnCorners *self, int x);
int SquareWithCirclesOnCorners_get_x__inh_0(SquareWithCirclesOnCorners *self);
int SquareWithCirclesOnCorners_get_side__inh_0(SquareWithCirclesOnCorners *self);
int SquareWithCirclesOnCorners_get_radius__inh_0(SquareWithCirclesOnCorners *self);

void SquareWithCirclesOnCorners__init__int_int(SquareWithCirclesOnCorners *self, int side, int radius);

void SquareWithCirclesOnCorners__init__int_int(SquareWithCirclesOnCorners *self, int side, int radius) {
    self->side = side;
    self->radius = radius;
}

int SquareWithCirclesOnCorners_area(SquareWithCirclesOnCorners *self) {
    int int_pi;
    int_pi = 3;
    return SquareWithCirclesOnCorners_get_side__inh_0(self) * SquareWithCirclesOnCorners_get_side__inh_0(self) + 3 * int_pi * SquareWithCirclesOnCorners_get_radius__inh_0(self) * SquareWithCirclesOnCorners_get_radius__inh_0(self);
}

void SquareWithCirclesOnCorners_move__inh_3_int_3_int(SquareWithCirclesOnCorners *self, int dx, int dy) {
    self->x = self->x + dx;
    self->y = self->y + dy;
}

void SquareWithCirclesOnCorners_move__inh_3_int(SquareWithCirclesOnCorners *self, int dx) {
    self->x = self->x + dx;
}

void SquareWithCirclesOnCorners_set_x__inh_3_int(SquareWithCirclesOnCorners *self, int x) {
    self->x = x;
}

int SquareWithCirclesOnCorners_get_x__inh_0(SquareWithCirclesOnCorners *self) {
    return self->x;
}

int SquareWithCirclesOnCorners_get_side__inh_0(SquareWithCirclesOnCorners *self) {
    return self->side;
}

int SquareWithCirclesOnCorners_get_radius__inh_0(SquareWithCirclesOnCorners *self) {
    return self->radius;
}

typedef struct SquareWithCirclesOnCorners2 {
    Square s;
    Circle c;
} SquareWithCirclesOnCorners2;

int SquareWithCirclesOnCorners2_area(SquareWithCirclesOnCorners2 *self);


void SquareWithCirclesOnCorners2__init__int_int(SquareWithCirclesOnCorners2 *self, int side, int radius);

void SquareWithCirclesOnCorners2__init__int_int(SquareWithCirclesOnCorners2 *self, int side, int radius) {
    Square__init__int(&self->s, side);
    Circle__init__int(&self->c, radius);
}

int SquareWithCirclesOnCorners2_area(SquareWithCirclesOnCorners2 *self) {
    int int_pi_part;
    int_pi_part = 3;
    return Square_get_side(&self->s) * Square_get_side(&self->s) + 3 * int_pi_part * Circle_get_radius(&self->c) * Circle_get_radius(&self->c);
}

int main(void) {
    Circle c;
    Square s;
    SquareWithCirclesOnCorners s1;
    SquareWithCirclesOnCorners2 s2;
    {
        Circle__init__int(&c, 4);
        printf("%d\n", Circle_area(&c));
        Square__init__int(&s, 4);
        printf("%d\n", Square_area(&s));
        SquareWithCirclesOnCorners__init__int_int(&s1, 3, 5);
        SquareWithCirclesOnCorners2__init__int_int(&s2, 3, 5);
        printf("%d\n", SquareWithCirclesOnCorners_area(&s1));
        printf("%d\n", SquareWithCirclesOnCorners2_area(&s2));
    }
    return 0;
}
