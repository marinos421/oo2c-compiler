import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

from antlr4 import CommonTokenStream, InputStream, ParseTreeWalker
from oosLexer import oosLexer
from oosParser import oosParser
from symbol_collector import SymbolCollector
from semantic_analyzer import SemanticAnalyzer
from c_code_generator import CCodeGenerator


def analyze(source):
    parser = oosParser(CommonTokenStream(oosLexer(InputStream(source))))
    tree = parser.startRule()
    assert parser.getNumberOfSyntaxErrors() == 0
    walker = ParseTreeWalker()
    collector = SymbolCollector()
    walker.walk(collector, tree)
    analyzer = SemanticAnalyzer(collector)
    walker.walk(analyzer, tree)
    return tree, analyzer


SOURCE = '''
class Shape:
    int x;;
    def __init__(self): Shape
        self.x = 0
    ;;
    def run(self): int
        return self.move(1) + self.move(2, 3)
    ;;
    def move(self, int dx): int
        return dx + 10
    ;;
    def move(self, int dx, int dy): int
        return dx + dy + 20
    ;;
    def move(self, Shape other): int
        return other.x + 30
    ;;
class Circle(Shape):
    def __init__(self): Circle
        self.x = 4
    ;;
class main:
    def main(self): -
        Shape s; Circle c;;
        s = Shape();
        c = Circle();
        print s.move(7), s.move(7, 8), s.move(s), s.run(), c.move(3), s.move(s.move(1))
    ;;
'''


class TestMethodOverloading(unittest.TestCase):
    def test_scopes_and_signatures(self):
        _, analyzer = analyze(SOURCE)
        self.assertEqual(analyzer.errors, [])
        overloads = analyzer.collector.method_overloads['Shape', 'move']
        self.assertEqual(set(overloads), {('int',), ('int', 'int'), ('Shape',)})
        self.assertIn('dy', overloads['int', 'int'][0].symbols)
        self.assertNotIn('dy', overloads['int',][0].symbols)

    def test_duplicate_signature(self):
        source = SOURCE.replace('def move(self, Shape other): int\n        return other.x + 30',
                                'def move(self, int other): int\n        return other + 30')
        _, analyzer = analyze(source)
        self.assertTrue(any("Duplicate declaration of 'move'" in e for e in analyzer.errors))

    def test_wrong_count(self):
        _, analyzer = analyze(SOURCE.replace('s.move(7)', 's.move()'))
        self.assertTrue(any('Argument count mismatch' in e for e in analyzer.errors))

    def test_wrong_type(self):
        _, analyzer = analyze(SOURCE.replace('s.move(7)', 's.move(c)'))
        self.assertTrue(any('Argument type mismatch' in e for e in analyzer.errors))

    def test_self_wrong_count(self):
        _, analyzer = analyze(SOURCE.replace('self.move(1)', 'self.move()'))
        self.assertTrue(any('Argument count mismatch' in e for e in analyzer.errors))

    def test_distinct_return_types(self):
        source = SOURCE.replace('def move(self, Shape other): int\n        return other.x + 30',
                                'def move(self, Shape other): Shape\n        return other.x + 30')
        _, analyzer = analyze(source)
        self.assertTrue(any("Return type mismatch: expected 'Shape'" in e for e in analyzer.errors))

    @unittest.skipUnless(shutil.which('gcc'), 'GCC is not on PATH')
    def test_end_to_end(self):
        tree, analyzer = analyze(SOURCE)
        self.assertEqual(analyzer.errors, [])
        generator = CCodeGenerator(analyzer)
        ParseTreeWalker().walk(generator, tree)
        code = generator.get_code()
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory)
            c_file = path / 'test.c'
            exe = path / 'test.exe'
            c_file.write_text(code, encoding='utf-8')
            result = subprocess.run(['gcc', '-std=c11', '-Wall', '-Wextra', '-pedantic-errors', str(c_file), '-o', str(exe)], capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stderr)
            result = subprocess.run([str(exe)], capture_output=True, text=True, check=True, timeout=5)
            self.assertEqual(result.stdout.splitlines(), ['17', '35', '30', '36', '13', '21'])


if __name__ == '__main__':
    unittest.main()
