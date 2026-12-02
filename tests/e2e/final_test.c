#include <stdio.h>

typedef struct Animal {
    int age;
} Animal;

void Animal__init__int(Animal *self, int age);

void Animal__init__int(Animal *self, int age) {
    self->age = age;
}

void Animal_show(Animal *self);

void Animal_show(Animal *self) {
    printf("%d\n", self->age);
}

int Animal_getAge(Animal *self);

int Animal_getAge(Animal *self) {
    return self->age;
}

typedef struct Dog {
    int age;
    int weight;
} Dog;

void Dog__init__int_int(Dog *self, int age, int weight);

void Dog__init__int_int(Dog *self, int age, int weight) {
    self->age = age;
    self->weight = weight;
}

void Dog_showInherited(Dog *self);

void Dog_showInherited(Dog *self) {
    Animal_show((Animal *)self);
}

int Dog_getWeight(Dog *self);

int Dog_getWeight(Dog *self) {
    return self->weight;
}

void Dog_increaseWeight(Dog *self, int amount);

void Dog_increaseWeight(Dog *self, int amount) {
    self->weight = self->weight + amount;
}

typedef struct Calculator {
    unsigned char _oo2c_dummy;
} Calculator;

void Calculator__init__0(Calculator *self);

void Calculator__init__0(Calculator *self) {
    (void)self;
}

int Calculator_total(Calculator *self, Dog *d);

int Calculator_total(Calculator *self, Dog *d) {
    (void)self;
    return Animal_getAge((Animal *)d) + Dog_getWeight(d);
}

int main(void) {
    Dog d;
    Calculator c;
    int result;
    int i;
    Dog__init__int_int(&d, 5, 10);
    Calculator__init__0(&c);
    Dog_showInherited(&d);
    printf("%d\n", Dog_getWeight(&d));
    Dog_increaseWeight(&d, 5);
    printf("%d\n", Dog_getWeight(&d));
    result = Calculator_total(&c, &d);
    printf("%d\n", result);
    if (result > 15) {
        printf("%d\n", 100);
    } else {
        printf("%d\n", 200);
    }
    i = 0;
    while (i < 3) {
        printf("%d\n", i);
        i = i + 1;
    }
    return 0;
}
