#include <stdio.h>

typedef struct Counter {
    int value;
} Counter;

int Counter_getValue(Counter *self);
void Counter_increment(Counter *self);


void Counter__init__int(Counter *self, int value);

void Counter__init__int(Counter *self, int value) {
    self->value = value;
}

int Counter_getValue(Counter *self) {
    return self->value;
}

void Counter_increment(Counter *self) {
    self->value = self->value + 1;
}

int main(void) {
    Counter c;
    int x;
    Counter__init__int(&c, 10);
    x = 20;
    printf("%d\n", Counter_getValue(&c));
    printf("%d\n", x);
    Counter_increment(&c);
    printf("%d\n", Counter_getValue(&c));
    return 0;
}
