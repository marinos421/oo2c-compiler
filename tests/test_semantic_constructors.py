
import unittest

from tests.test_semantic_variables import analyze


class TestSemanticConstructors(unittest.TestCase):

    def test_constructor_wrong_assignment_type(self):
        source = """
class Person:
    def __init__(self): Person
    ;;

class main:
    def main(self): -
        int x;;
        x = Person();;
"""
        errors = analyze(source)

        self.assertTrue(
            any(
                "Type mismatch" in error
                for error in errors
            )
        )

    
    def test_constructor_valid_assignment(self):
        source = """
class Person:
    def __init__(self): Person
    ;;

class main:
    def main(self): -
        Person p;;
        p = Person();;
"""
        errors = analyze(source)

        self.assertEqual(errors, [])

    
    def test_constructor_wrong_argument_count(self):
        source = """
class Person:
    def __init__(self, int age): Person
    ;;

class main:
    def main(self): -
        Person p;;
        p = Person();;
"""
        errors = analyze(source)

        self.assertTrue(
            any(
                "Constructor argument count mismatch" in error
                for error in errors
            )
        )

    
    def test_multiple_constructors(self):
        source = """
class Person:
    def __init__(self): Person
    ;;

    def __init__(self, int age): Person
    ;;

class main:
    def main(self): -
        Person a, b;;
        a = Person();
        b = Person(20);;
"""
        errors = analyze(source)

        self.assertEqual(errors, [])

    
    def test_constructor_overloading_by_type(self):
        source = """
class Person:
    def __init__(self, int age): Person
    ;;

    def __init__(self, Person other): Person
    ;;

class main:
    def main(self): -
        Person p, other;;
        p = Person(20);
        p = Person(other);;
"""
        errors = analyze(source)

        self.assertEqual(errors, [])


    def test_constructor_no_matching_overload(self):
        source = """
class Animal:
    def __init__(self): Animal
    ;;

class Person:
    def __init__(self, int age): Person
    ;;

    def __init__(self, Person other): Person
    ;;

class main:
    def main(self): -
        Person p;
        Animal animal;;
        p = Person(animal);;
"""
        errors = analyze(source)

        self.assertTrue(
            any(
                "No matching constructor" in error
                for error in errors
            )
        )


if __name__ == "__main__":
    unittest.main()
