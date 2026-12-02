
import unittest

from antlr4 import InputStream, CommonTokenStream, ParseTreeWalker

from oosLexer import oosLexer
from oosParser import oosParser
from c_code_generator import CCodeGenerator


class TestCCodeGenerator(unittest.TestCase):

    def test_class_to_struct(self):
        source = """
class Person:
    int age, height;;

    def __init__(self): Person
    ;;

class main:
    def main(self): -
    ;;
"""

        lexer = oosLexer(InputStream(source))
        tokens = CommonTokenStream(lexer)
        parser = oosParser(tokens)

        tree = parser.startRule()

        self.assertEqual(
            parser.getNumberOfSyntaxErrors(), 0
        )

        generator = CCodeGenerator()
        walker = ParseTreeWalker()
        walker.walk(generator, tree)

        generated_code = generator.get_code()

        self.assertIn(
            "typedef struct Person {",
            generated_code
        )
        self.assertIn("int age;", generated_code)
        self.assertIn("int height;", generated_code)
        self.assertIn("} Person;", generated_code)
        
    
    def test_method_function_signature(self):
        source = """
class Person:
    int age;;

    def __init__(self): Person
    ;;

    def getAge(self): int
        return self.age
    ;;

class main:
    def main(self): -
    ;;
"""

        lexer = oosLexer(InputStream(source))
        tokens = CommonTokenStream(lexer)
        parser = oosParser(tokens)

        tree = parser.startRule()

        self.assertEqual(
            parser.getNumberOfSyntaxErrors(), 0
        )

        generator = CCodeGenerator()
        walker = ParseTreeWalker()
        walker.walk(generator, tree)

        generated_code = generator.get_code()

        self.assertIn(
            "int Person_getAge(Person *self)",
            generated_code
        )

    
    def test_method_return_body(self):
        source = """
class Person:
    int age;;

    def __init__(self): Person
    ;;

    def getAge(self): int
        return self.age
    ;;

class main:
    def main(self): -
    ;;
"""

        lexer = oosLexer(InputStream(source))
        tokens = CommonTokenStream(lexer)
        parser = oosParser(tokens)

        tree = parser.startRule()

        self.assertEqual(
            parser.getNumberOfSyntaxErrors(), 0
        )

        generator = CCodeGenerator()
        walker = ParseTreeWalker()
        walker.walk(generator, tree)

        generated_code = generator.get_code()

        self.assertIn(
            "int Person_getAge(Person *self) {",
            generated_code
        )

        self.assertIn(
            "return self->age;",
            generated_code
        )

        self.assertIn(
            "}",
            generated_code
        )

    
    def test_method_return_integer(self):
        source = """
class Person:
    def __init__(self): Person
    ;;

    def getNumber(self): int
        return 10
    ;;

class main:
    def main(self): -
    ;;
"""

        lexer = oosLexer(InputStream(source))
        tokens = CommonTokenStream(lexer)
        parser = oosParser(tokens)

        tree = parser.startRule()

        self.assertEqual(
            parser.getNumberOfSyntaxErrors(), 0
        )

        generator = CCodeGenerator()
        walker = ParseTreeWalker()
        walker.walk(generator, tree)

        generated_code = generator.get_code()

        self.assertIn(
            "int Person_getNumber(Person *self) {",
            generated_code
        )

        self.assertIn(
            "return 10;",
            generated_code
        )
        
    
    def test_method_assignment_body(self):
        source = """
class Person:
    int age;;

    def __init__(self): Person
    ;;

    def setAge(self, int age): -
        self.age = age
    ;;

class main:
    def main(self): -
    ;;
"""

        lexer = oosLexer(InputStream(source))
        tokens = CommonTokenStream(lexer)
        parser = oosParser(tokens)

        tree = parser.startRule()

        self.assertEqual(
            parser.getNumberOfSyntaxErrors(), 0
        )

        generator = CCodeGenerator()
        walker = ParseTreeWalker()
        walker.walk(generator, tree)

        generated_code = generator.get_code()

        self.assertIn(
            "void Person_setAge(Person *self, int age) {",
            generated_code
        )

        self.assertIn(
            "self->age = age;",
            generated_code
        )

    def test_method_local_variable_declaration(self):
        source = """
    class Person:
        def __init__(self): Person
        ;;
    
        def test(self, int x): int
            int y;;
            y = x;
            return y
        ;;
    
    class main:
        def main(self): -
        ;;
    """
    
        lexer = oosLexer(InputStream(source))
        tokens = CommonTokenStream(lexer)
        parser = oosParser(tokens)
    
        tree = parser.startRule()
    
        self.assertEqual(
            parser.getNumberOfSyntaxErrors(), 0
        )
    
        generator = CCodeGenerator()
        walker = ParseTreeWalker()
        walker.walk(generator, tree)
    
        generated_code = generator.get_code()
    
        self.assertIn(
            "int y;",
            generated_code
        )
    
        self.assertIn(
            "y = x;",
            generated_code
        )
    
        self.assertIn(
            "return y;",
            generated_code
        )
    
    def test_print_statement(self):
        source = """
class Person:
    int age;;

    def __init__(self): Person
    ;;

    def showAge(self): -
        print self.age
    ;;

class main:
    def main(self): -
    ;;
"""

        lexer = oosLexer(InputStream(source))
        tokens = CommonTokenStream(lexer)
        parser = oosParser(tokens)

        tree = parser.startRule()

        self.assertEqual(
            parser.getNumberOfSyntaxErrors(), 0
        )

        generator = CCodeGenerator()
        walker = ParseTreeWalker()
        walker.walk(generator, tree)

        generated_code = generator.get_code()

        self.assertIn(
            'printf("%d\\n", self->age);',
            generated_code
        )

    def test_control_flow_and_io(self):
        source = """
    class Counter:
        int value;;

        def __init__(self): Counter
        ;;

        def test(self, int x): -
            input self.value;
            if (x > 0):
                print x;
            else:
                print self.value;
            endif;
            while (x > 0):
                x = x - 1
            endwhile
        ;;

    class main:
        def main(self): -
        ;;
    """

        lexer = oosLexer(InputStream(source))
        tokens = CommonTokenStream(lexer)
        parser = oosParser(tokens)

        tree = parser.startRule()

        self.assertEqual(
            parser.getNumberOfSyntaxErrors(),
            0
        )

        generator = CCodeGenerator()

        walker = ParseTreeWalker()
        walker.walk(generator, tree)

        code = generator.get_code()

        self.assertIn(
            'scanf("%d", &self->value);',
            code
        )

        self.assertIn(
            "if (x > 0) {",
            code
        )

        self.assertIn(
            'printf("%d\\n", x);',
            code
        )

        self.assertIn(
            "} else {",
            code
        )

        self.assertIn(
            "while (x > 0) {",
            code
        )

        self.assertIn(
            "x = x - 1;",
            code
        )
        
    def test_object_parameters(self):
        source = """
    class Person:
        int age;;

        def __init__(self, int age): Person
            self.age = age
        ;;

        def show(self): -
            print self.age
        ;;

    class Box:
        def __init__(self): Box
        ;;

        def readAge(self, Person other): int
            return other.age
        ;;

        def showPerson(self, Person other): -
            other.show()
        ;;

    class main:
        def main(self): -
            Person p;
            Box b;
            int x;;
            p = Person(20);
            b = Box();
            b.showPerson(p);
            x = b.readAge(p);
            print x
        ;;
    """

        lexer = oosLexer(InputStream(source))
        tokens = CommonTokenStream(lexer)
        parser = oosParser(tokens)

        tree = parser.startRule()

        self.assertEqual(
            parser.getNumberOfSyntaxErrors(),
            0
        )

        generator = CCodeGenerator()
        walker = ParseTreeWalker()
        walker.walk(generator, tree)

        code = generator.get_code()

        self.assertIn(
            "int Box_readAge(Box *self, Person *other)",
            code
        )

        self.assertIn(
            "return other->age;",
            code
        )

        self.assertIn(
            "Person_show(other);",
            code
        )

        self.assertIn(
            "Box_showPerson(&b, &p);",
            code
        )

        self.assertIn(
            "x = Box_readAge(&b, &p);",
            code
        )      
            
    def test_constructor_call_and_main(self):
        source = """
    class Person:
        int age;;

        def __init__(self, int age): Person
            self.age = age
        ;;

    class main:
        def main(self): -
            Person p;;
            p = Person(20)
        ;;
    """

        lexer = oosLexer(InputStream(source))
        tokens = CommonTokenStream(lexer)
        parser = oosParser(tokens)

        tree = parser.startRule()

        self.assertEqual(
            parser.getNumberOfSyntaxErrors(),
            0
        )

        generator = CCodeGenerator()

        walker = ParseTreeWalker()
        walker.walk(generator, tree)

        code = generator.get_code()

        self.assertIn(
            "void Person__init__int(Person *self, int age)",
            code
        )

        self.assertIn(
            "self->age = age;",
            code
        )

        self.assertIn(
            "int main(void) {",
            code
        )

        self.assertIn(
            "Person p;",
            code
        )

        self.assertIn(
            "Person__init__int(&p, 20);",
            code
        )

        self.assertIn(
            "return 0;",
            code
        )
        
    def test_method_calls(self):
        source = """
class Person:
    int age;;

    def __init__(self, int age): Person
        self.age = age
    ;;

    def getAge(self): int
        return self.age
    ;;

    def show(self): -
        print self.age
    ;;

    def showAgain(self): -
        self.show()
    ;;

class main:
    def main(self): -
        Person p;
        int x;;
        p = Person(20);
        p.show();
        x = p.getAge();
        print x
    ;;
"""

        lexer = oosLexer(InputStream(source))
        tokens = CommonTokenStream(lexer)
        parser = oosParser(tokens)

        tree = parser.startRule()

        self.assertEqual(
            parser.getNumberOfSyntaxErrors(),
            0
        )

        generator = CCodeGenerator()

        walker = ParseTreeWalker()
        walker.walk(generator, tree)

        code = generator.get_code()

        self.assertIn(
            "Person_show(&p);",
            code
        )

        self.assertIn(
            "x = Person_getAge(&p);",
            code
        )

        self.assertIn(
            "Person_show(self);",
            code
        )
        
    def test_inheritance(self):
        source = """
class Animal:
    int age;;

    def __init__(self, int age): Animal
        self.age = age
    ;;

    def show(self): -
        print self.age
    ;;

class Dog(Animal):
    int weight;;

    def __init__(self, int weight): Dog
        self.weight = weight
    ;;

    def showInherited(self): -
        self.show()
    ;;

class main:
    def main(self): -
        Dog d;;
        d = Dog(10);
        d.show()
    ;;
"""

        lexer = oosLexer(InputStream(source))
        tokens = CommonTokenStream(lexer)
        parser = oosParser(tokens)

        tree = parser.startRule()

        self.assertEqual(
            parser.getNumberOfSyntaxErrors(),
            0
        )

        generator = CCodeGenerator()

        walker = ParseTreeWalker()
        walker.walk(generator, tree)

        code = generator.get_code()

        self.assertIn(
            "typedef struct Dog {",
            code
        )

        self.assertIn(
            "int age;",
            code
        )

        self.assertIn(
            "int weight;",
            code
        )

        self.assertIn(
            "Dog_show__inh_0(&d);",
            code
        )

        self.assertIn(
            "Dog_show__inh_0(self);",
            code
        )

        self.assertIn(
            "void Dog_show__inh_0(Dog *self) {",
            code
        )

        self.assertNotIn(
            "(Animal *)",
            code
        )
        

        
if __name__ == "__main__":
    unittest.main()
