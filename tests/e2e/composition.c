#include <stdio.h>

typedef struct Engine {
    int power;
} Engine;

int Engine_getPower(Engine *self);
void Engine_increasePower(Engine *self, int amount);


void Engine__init__int(Engine *self, int power);

void Engine__init__int(Engine *self, int power) {
    self->power = power;
}

int Engine_getPower(Engine *self) {
    return self->power;
}

void Engine_increasePower(Engine *self, int amount) {
    self->power = self->power + amount;
}

typedef struct Car {
    Engine engine;
} Car;

int Car_getPower(Car *self);
void Car_upgrade(Car *self, int amount);


void Car__init__int(Car *self, int power);

void Car__init__int(Car *self, int power) {
    Engine__init__int(&self->engine, power);
}

int Car_getPower(Car *self) {
    return Engine_getPower(&self->engine);
}

void Car_upgrade(Car *self, int amount) {
    Engine_increasePower(&self->engine, amount);
}

int main(void) {
    Car c;
    Car__init__int(&c, 100);
    printf("%d\n", Car_getPower(&c));
    Car_upgrade(&c, 50);
    printf("%d\n", Car_getPower(&c));
    return 0;
}
