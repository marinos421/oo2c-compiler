import sys
from pathlib import Path

from antlr4 import CommonTokenStream, FileStream, ParseTreeWalker

from c_code_generator import CCodeGenerator

from symbol_collector import SymbolCollector
from semantic_analyzer import SemanticAnalyzer
from antlr4.error.ErrorListener import ErrorListener

from oosLexer import oosLexer
from oosParser import oosParser


class CompilerErrorListener(ErrorListener):
    def __init__(self):
        super().__init__()
        self.error_count = 0

    def syntaxError(
        self, recognizer, offendingSymbol, line, column, msg, e
    ):
        self.error_count += 1
        print(
            f"Error at line {line}, column {column + 1}: {msg}",
            file=sys.stderr,
        )


def main():
    if len(sys.argv) != 2:
        print("Usage: python main.py <source.oos>", file=sys.stderr)
        return 1

    try:
        source = FileStream(sys.argv[1], encoding="utf-8")
    except (OSError, UnicodeError) as error:
        print(f"Cannot read source file: {error}", file=sys.stderr)
        return 1

    errors = CompilerErrorListener()

    lexer = oosLexer(source)
    lexer.removeErrorListeners()
    lexer.addErrorListener(errors)

    tokens = CommonTokenStream(lexer)

    parser = oosParser(tokens)
    parser.removeErrorListeners()
    parser.addErrorListener(errors)

    tree = parser.startRule()

    if errors.error_count > 0:
        print(f"Analysis failed: {errors.error_count} error(s).")
        return 1

    walker = ParseTreeWalker()
    collector = SymbolCollector()
    walker.walk(collector, tree)
    if collector.errors:
        for error in collector.errors:
            print(error, file=sys.stderr)
        return 1

    analyzer = SemanticAnalyzer(collector)

    # Stop before semantic analysis if inheritance is invalid.
    if analyzer.errors:
        for error in analyzer.errors:
            print(error, file=sys.stderr)

        return 1

    walker.walk(analyzer, tree)
    generator = CCodeGenerator(analyzer)
    try:
        walker.walk(generator, tree)
    except NotImplementedError as error:
        print(f"Code generation failed: {error}", file=sys.stderr)
        return 1

    generated_code = generator.get_code()

    source_path = Path(sys.argv[1])
    output_path = source_path.with_suffix(".c")

    try:
        output_path.write_text(
            generated_code,
            encoding="utf-8"
        )
    except OSError as error:
        print(
            f"Cannot write output file: {error}",
            file=sys.stderr
        )
        return 1

    print(
        f"Compilation completed successfully: {output_path}"
    )

    return 0


if __name__ == "__main__":
    sys.exit(main())
