#include <stdio.h>

typedef struct Person {
    int age;
} Person;

void Person__init__int(Person *self, int age);

void Person__init__int(Person *self, int age) {
    self->age = age;
}

int Person_getAge(Person *self);

int Person_getAge(Person *self) {
    return self->age;
}

void Person_show(Person *self);

void Person_show(Person *self) {
    printf("%d\n", self->age);
}

int main(void) {
    Person p;
    int x;
    Person__init__int(&p, 20);
    Person_show(&p);
    x = Person_getAge(&p);
    printf("%d\n", x);
    return 0;
}
