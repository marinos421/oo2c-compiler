import re

from oosListener import oosListener
from antlr4 import ParseTreeWalker
from symbol_collector import SymbolCollector
from semantic_analyzer import SemanticAnalyzer


class CCodeGenerator(oosListener):
    def __init__(self, analyzer=None):
        self.output = [
            "#include <stdio.h>",
            ""
        ]
        self.class_names = set()
        self.local_types = {}
        self.current_class = None
        self.pointer_objects = set()
        self.class_parents = {}
        self.class_fields = {}
        self.class_methods = {}
        self.class_method_contexts = {}
        self.analyzer = analyzer

    def enterStartRule(self, ctx):
        if self.analyzer is None:
            walker = ParseTreeWalker()
            collector = SymbolCollector()
            walker.walk(collector, ctx)
            self.analyzer = SemanticAnalyzer(collector)
            walker.walk(self.analyzer, ctx)

    def method_c_name(self, owner, name, signature):
        return self.analyzer.collector.method_c_name(owner, name, signature)

    def selected_method(self, func_call, receiver_type=None):
        result = self.analyzer.resolved_calls.get(func_call)

        if result is None:
            raise NotImplementedError(
                f"Cannot resolve method '{func_call.getText()}' "
                f"at line {func_call.start.line}"
            )

        owner, name, signature, _ = result

        if receiver_type is not None and owner != receiver_type:
            own_methods = self.class_method_contexts.get(
                receiver_type, {}
            )

            if (name, signature) in own_methods:
                return receiver_type, self.method_c_name(
                    receiver_type,
                    name,
                    signature
                )

            return receiver_type, self.inherited_method_c_name(
                receiver_type,
                name,
                signature
            )

        return owner, self.method_c_name(
            owner,
            name,
            signature
        )


    def enterClass_def(self, ctx):
        class_name = ctx.class_name(0).getText()
        self.current_class = class_name
        self.class_names.add(class_name)

        parents = [
            parent.getText()
            for parent in ctx.class_name()[1:]
        ]

        self.class_parents[class_name] = parents
        
        self.class_method_contexts[class_name] = {}

        for method in ctx.class_body().method_def():
            method_name = method.ID().getText()

            parameter_types = tuple(
                type_ctx.getText()
                for type_ctx in method.parameters().parlist().types()
            )

            signature = (method_name, parameter_types)

            self.class_method_contexts[class_name][signature] = method

        self.class_methods[class_name] = {
            method.ID().getText()
            for method in ctx.class_body().method_def()
        }

        fields = []
        field_names = set()

        # Inherited fields first.
        for parent in parents:
            for type_name, field_name in self.class_fields.get(
                parent, []
            ):
                if field_name not in field_names:
                    fields.append((type_name, field_name))
                    field_names.add(field_name)

        # Fields declared directly in this class.
        for declaration in ctx.declarations().decl_line():
            type_name = declaration.types().getText()

            for identifier in declaration.ID():
                field_name = identifier.getText()

                if field_name not in field_names:
                    fields.append((type_name, field_name))
                    field_names.add(field_name)

        self.class_fields[class_name] = fields

        self.output.append(
            f"typedef struct {class_name} {{"
        )

        if not fields:
            self.output.append("    unsigned char _oo2c_dummy;")

        for type_name, field_name in fields:
            self.output.append(
                f"    {type_name} {field_name};"
            )

        self.output.append(
            f"}} {class_name};"
        )
        self.output.append("")

        # All method prototypes must precede bodies (including constructors).
        for method in ctx.class_body().method_def():
            name = method.ID().getText()
            types = tuple(t.getText() for t in method.parameters().parlist().types())
            ret = method.return_type().getText()
            ret = "void" if ret == "-" else ret
            args = [f"{class_name} *self"]
            for t, ident in zip(types, method.parameters().parlist().ID()):
                args.append(f"{t} {'*' if t in self.class_names else ''}{ident.getText()}")
            self.output.append(f"{ret} {self.method_c_name(class_name, name, types)}({', '.join(args)});")
        self.output.append("")
        self.generate_inherited_prototypes(class_name)

    def exitClass_def(self, ctx):
        class_name = self.current_class

        available_methods = self.collect_inherited_methods(
            class_name
        )

        own_methods = self.class_method_contexts.get(
            class_name, {}
        )

        for signature, method_ctx in available_methods.items():

            if signature in own_methods:
                continue

            method_name, parameter_types = signature

            c_name = self.inherited_method_c_name(
                class_name,
                method_name,
                parameter_types
            )

            self.enterMethod_def(
                method_ctx,
                c_name=c_name
            )

        self.current_class = None

    def enterConstructor_def(self, ctx):
        class_name = self.current_class
        self.pointer_objects = {"self"}

        parameters = [
            f"{class_name} *self"
        ]

        parameter_types = []

        parlist = ctx.parameters().parlist()

        for type_ctx, id_ctx in zip(
            parlist.types(),
            parlist.ID()
        ):
            type_name = type_ctx.getText()
            parameter_name = id_ctx.getText()

            parameter_types.append(type_name)

            if type_name in self.class_names:
                parameters.append(
                    f"{type_name} *{parameter_name}"
                )
                self.pointer_objects.add(parameter_name)
            else:
                parameters.append(
                    f"{type_name} {parameter_name}"
                )

        if parameter_types:
            suffix = "_".join(parameter_types)
        else:
            suffix = "0"

        function_name = (
            f"{class_name}__init__{suffix}"
        )

        parameter_list = ", ".join(parameters)

        signature = (
            f"void {function_name}"
            f"({parameter_list})"
        )

        # Prototype
        self.output.append(f"{signature};")
        self.output.append("")

        # Track parameter/local types.
        self.local_types = {
            "self": class_name
        }

        for type_ctx, id_ctx in zip(
            parlist.types(),
            parlist.ID()
        ):
            self.local_types[id_ctx.getText()] = (
                type_ctx.getText()
            )

        body_lines = []

        declarations = (
            ctx.method_body().declarations()
        )

        for declaration in declarations.decl_line():
            type_name = declaration.types().getText()

            for identifier in declaration.ID():
                variable_name = identifier.getText()

                self.local_types[
                    variable_name
                ] = type_name

                body_lines.append(
                    f"    {type_name} {variable_name};"
                )

        statements = ctx.method_body().statements()

        if statements is not None:
            for statement in statements.statement():
                code = self.generate_statement(
                    statement,
                    indent=1
                )

                if code is None:
                    raise NotImplementedError(f"Unsupported statement at line {statement.start.line}")

                body_lines.append(code)

        self.output.append(f"{signature} {{")
        if not re.search(r"\bself\b", "\n".join(body_lines)):
            self.output.append("    (void)self;")
        self.output.extend(body_lines)
        self.output.append("}")
        self.output.append("")


    def enterMethod_def(self, ctx, c_name=None):
        method_name = ctx.ID().getText()
        return_type = ctx.return_type().getText()
        if return_type == "-":
            return_type = "void"
            
        self.current_return_type = return_type
        parameters = [f"{self.current_class} *self"]
        parlist = ctx.parameters().parlist()
        self.local_types = {
            "self": self.current_class
        }
        self.pointer_objects = {"self"}

        for type_ctx, id_ctx in zip(
            parlist.types(),
            parlist.ID()
        ):
            type_name = type_ctx.getText()
            parameter_name = id_ctx.getText()

            self.local_types[parameter_name] = type_name

            if type_name in self.class_names:
                parameters.append(
                    f"{type_name} *{parameter_name}"
                )
                self.pointer_objects.add(parameter_name)
            else:
                parameters.append(
                    f"{type_name} {parameter_name}"
                )

        parameter_types = tuple(
            t.getText()
            for t in parlist.types()
        )

        if c_name is None:
            c_name = self.method_c_name(
                self.current_class,
                method_name,
                parameter_types
            )

        signature = (
            f"{return_type} {c_name}"
            f"({', '.join(parameters)})"
        )


        statements = ctx.method_body().statements()
        body_lines = []

        declarations = ctx.method_body().declarations()

        for declaration in declarations.decl_line():
            type_name = declaration.types().getText()
            for identifier in declaration.ID():
                variable_name = identifier.getText()
                self.local_types[variable_name] = type_name
                body_lines.append(
                    f"    {type_name} {variable_name};"
                )

        statement_list = statements.statement() if statements is not None else []

        for statement in statement_list:
            code = self.generate_statement(statement, indent=1)

            if code is None:
                raise NotImplementedError(f"Unsupported statement at line {statement.start.line}")

            body_lines.append(code)

        self.output.append(f"{signature} {{")
        if not re.search(r"\bself\b", "\n".join(body_lines)):
            self.output.append("    (void)self;")
        self.output.extend(body_lines)
        self.output.append("}")
        self.output.append("")

    def get_constructor_call(self, expression):
        # Constructor call must currently be a simple ClassName(arguments).

        if expression.optional_sign().getText():
            return None

        terms = expression.term()

        if len(terms) != 1:
            return None

        factors = terms[0].factor()

        if len(factors) != 1:
            return None

        factor = factors[0]

        func_call = factor.func_call()

        if func_call is None:
            return None

        class_name = func_call.ID().getText()

        if class_name not in self.class_names:
            return None

        return func_call

    def get_simple_expression_type(self, expression):
        terms = expression.term()

        # Arithmetic expression -> int
        if len(terms) != 1:
            return "int"

        term = terms[0]

        if len(term.factor()) != 1:
            return "int"

        factor = term.factor(0)

        if factor.INTEGER() is not None:
            return "int"

        if factor.reference() is not None:
            name = factor.reference().getText()

            if name == "self":
                return self.current_class

            if name.startswith("self."):
                # Fields are int in the required language subset.
                return "int"

            return self.local_types.get(name)

        return None

    def generate_arguments(self, ctx):
        expressions = ctx.arglist().expression()

        return [
            self.generate_call_argument(expression)
            for expression in expressions
        ]



    def generate_call_argument(self, expression):
        # Detect a simple variable reference.
        if (
            len(expression.term()) == 1
            and len(expression.term(0).factor()) == 1
        ):
            factor = expression.term(0).factor(0)

            if factor.reference() is not None:
                name = factor.reference().getText()

                type_name = self.local_types.get(name)

                if type_name in self.class_names:
                    if name in self.pointer_objects:
                        return name

                    return f"&{name}"

        return self.generate_expression(expression)

    def generate_statement(self, ctx, indent=0):
        prefix = "    " * indent

        # return
        if ctx.return_stat() is not None:
            return_ctx = ctx.return_stat()

            if return_ctx.getText() == "returnself":
                return_type = self.current_return_type

                # Return an object of the same class.
                if return_type == self.current_class:
                    return f"{prefix}return *self;"

                # Return the parent-class portion of an object.
                fields = self.class_fields.get(return_type, [])

                initializers = [
                    f".{field_name} = self->{field_name}"
                    for _, field_name in fields
                ]

                initializer = ", ".join(initializers) or "0"

                return (
                    f"{prefix}return "
                    f"({return_type}){{{initializer}}};"
                )

            # Normal return expression.
            expression = return_ctx.expression()

            return (
                f"{prefix}return "
                f"{self.generate_expression(expression)};"
            )

        # assignment
        if ctx.assignment_stat() is not None:
            assignment = ctx.assignment_stat()

            target = self.generate_assign_target(
                assignment.assign_target()
            )

            if target is None:
                return None

            expression_ctx = assignment.expression()

            # Check whether RHS is a constructor call.
            constructor_call = self.get_constructor_call(
                expression_ctx
            )

            if constructor_call is not None:
                class_name = (
                    constructor_call.ID().getText()
                )

                arguments = (
                    constructor_call
                    .arguments()
                    .arglist()
                    .expression()
                )

                argument_codes = [
                    self.generate_call_argument(argument)
                    for argument in arguments
                ]

                argument_types = [
                    self.get_simple_expression_type(argument)
                    for argument in arguments
                ]

                if argument_types:
                    suffix = "_".join(argument_types)
                else:
                    suffix = "0"

                constructor_name = (
                    f"{class_name}__init__{suffix}"
                )

                if argument_codes:
                    args = ", " + ", ".join(
                        argument_codes
                    )
                else:
                    args = ""

                return (
                    f"{prefix}{constructor_name}"
                    f"(&{target}{args});"
                )

            # Normal assignment.
            expression = self.generate_expression(
                expression_ctx
            )

            return (
                f"{prefix}{target} = {expression};"
            )

        # print
        if ctx.print_stat() is not None:
            print_ctx = ctx.print_stat()

            expressions = [
                self.generate_expression(expression)
                for expression in print_ctx.expression()
            ]

            lines = []

            for expression in expressions:
                lines.append(
                    f'{prefix}printf("%d\\n", {expression});'
                )

            return "\n".join(lines)

        # input
        if ctx.input_stat() is not None:
            input_ctx = ctx.input_stat()

            target = self.generate_assign_target(
                input_ctx.assign_target()
            )

            if target is None:
                return None

            return f'{prefix}scanf("%d", &{target});'

        # if / else
        if ctx.if_stat() is not None:
            if_ctx = ctx.if_stat()

            condition = self.generate_condition(
                if_ctx.condition()
            )

            lines = [
                f"{prefix}if ({condition}) {{"
            ]

            statements = if_ctx.statements()

            if statements is not None:
                for statement in statements.statement():
                    code = self.generate_statement(
                        statement,
                        indent + 1
                    )

                    if code is None:
                        return None

                    lines.append(code)

            lines.append(f"{prefix}}}")

            else_ctx = if_ctx.else_part()

            if else_ctx.statements() is not None:
                lines[-1] = f"{prefix}}} else {{"

                for statement in else_ctx.statements().statement():
                    code = self.generate_statement(
                        statement,
                        indent + 1
                    )

                    if code is None:
                        return None

                    lines.append(code)

                lines.append(f"{prefix}}}")

            return "\n".join(lines)

        # while
        if ctx.while_stat() is not None:
            while_ctx = ctx.while_stat()

            condition = self.generate_condition(
                while_ctx.condition()
            )

            lines = [
                f"{prefix}while ({condition}) {{"
            ]

            statements = while_ctx.statements()

            if statements is not None:
                for statement in statements.statement():
                    code = self.generate_statement(
                        statement,
                        indent + 1
                    )

                    if code is None:
                        return None

                    lines.append(code)

            lines.append(f"{prefix}}}")

            return "\n".join(lines)

        # method/function call used as a statement
        if ctx.direct_call_stat() is not None:
            call_ctx = ctx.direct_call_stat()

            if call_ctx.object_method_call() is not None:
                code = self.generate_object_method_call(
                    call_ctx.object_method_call()
                )

                if code is None:
                    return None

                return f"{prefix}{code};"

            if call_ctx.func_call() is not None:
                code = self.generate_self_method_call(
                    call_ctx.func_call()
                )

                return f"{prefix}{code};"

            return None

    def generate_expression(self, ctx):
        pieces = []

        sign = ctx.optional_sign().getText()

        if sign:
            pieces.append(sign)

        pieces.append(
            self.generate_term(ctx.term(0))
        )

        for operator, term in zip(
            ctx.add_oper(),
            ctx.term()[1:]
        ):
            pieces.append(
                f" {operator.getText()} "
                f"{self.generate_term(term)}"
            )

        return "".join(pieces)




    def generate_factor(self, ctx):
        if ctx.INTEGER() is not None:
            return ctx.INTEGER().getText()

        if ctx.expression() is not None:
            return (
                f"({self.generate_expression(ctx.expression())})"
            )

        if ctx.object_method_call() is not None:
            result = self.generate_object_method_call(
                ctx.object_method_call()
            )

            if result is None:
                raise NotImplementedError(
                    "Unknown object receiver type."
                )

            return result

        if ctx.func_call() is not None:
            name = ctx.func_call().ID().getText()

            # Constructor calls are handled separately
            # in assignment generation.
            if name in self.class_names:
                raise NotImplementedError(
                    "Constructor calls are handled "
                    "by assignment generation."
                )

            return self.generate_self_method_call(
                ctx.func_call()
            )

        if ctx.reference() is not None:
            return self.generate_reference(
                ctx.reference()
            )

        raise NotImplementedError(
            "Unsupported factor."
        )


    def generate_reference(self, ctx):
        value = ctx.getText()

        if value == "self":
            return "self"

        if value.startswith("self."):
            return (
                "self->"
                + value[len("self."):]
            )

        if "." in value:
            receiver, field = value.split(".", 1)

            if receiver in self.pointer_objects:
                return f"{receiver}->{field}"

            return f"{receiver}.{field}"

        return value

    def generate_assign_target(self, ctx):
        value = ctx.getText()

        if value.startswith("self."):
            return (
                "self->"
                + value[len("self."):]
            )

        if "." in value:
            receiver, field = value.split(".", 1)

            if receiver in self.pointer_objects:
                return f"{receiver}->{field}"

            return f"{receiver}.{field}"

        return value


    def generate_condition(self, ctx):
        parts = [
            self.generate_boolterm(ctx.boolterm(0))
        ]

        for boolterm in ctx.boolterm()[1:]:
            parts.append(
                f" || {self.generate_boolterm(boolterm)}"
            )

        return "".join(parts)


    def generate_boolterm(self, ctx):
        parts = [
            self.generate_boolfactor(ctx.boolfactor(0))
        ]

        for boolfactor in ctx.boolfactor()[1:]:
            parts.append(
                f" && {self.generate_boolfactor(boolfactor)}"
            )

        return "".join(parts)


    def generate_boolfactor(self, ctx):
        # expression rel_op expression
        if ctx.rel_oper() is not None:
            expressions = ctx.expression()

            left = self.generate_expression(expressions[0])
            right = self.generate_expression(expressions[1])

            operator = ctx.rel_oper().getText()

            return f"{left} {operator} {right}"

        # not [condition]
        if ctx.getChild(0).getText() == "not":
            condition = self.generate_condition(
                ctx.condition()
            )

            return f"!({condition})"

        # [condition]
        condition = self.generate_condition(
            ctx.condition()
        )

        return f"({condition})"

    def generate_term(self, ctx):
        pieces = [self.generate_factor(ctx.factor(0))]
        for operator, factor in zip(ctx.mul_oper(), ctx.factor()[1:]):
            pieces.append(f" {operator.getText()} {self.generate_factor(factor)}")
        return "".join(pieces)


    def enterMethod_main_def(self, ctx):
        self.local_types = {}
        self.pointer_objects = set()

        body_lines = []
        # Declarations at Main class level.
        main_class_ctx = ctx.parentCtx.parentCtx

        class_declarations = main_class_ctx.declarations()

        for declaration in class_declarations.decl_line():
            type_name = declaration.types().getText()

            for identifier in declaration.ID():
                variable_name = identifier.getText()

                self.local_types[variable_name] = type_name

                body_lines.append(
                    f"    {type_name} {variable_name};"
                )
                
        body_lines.append("    {")
        
        declarations = (
            ctx.method_body().declarations()
        )

        for declaration in declarations.decl_line():
            type_name = declaration.types().getText()

            for identifier in declaration.ID():
                variable_name = identifier.getText()

                self.local_types[
                    variable_name
                ] = type_name

                body_lines.append(
                    f"        {type_name} {variable_name};"
                )

        statements = ctx.method_body().statements()

        if statements is not None:
            for statement in statements.statement():
                code = self.generate_statement(
                    statement,
                    indent=2
                )

                if code is None:
                    raise NotImplementedError(f"Unsupported statement at line {statement.start.line}")

                body_lines.append(code)

        body_lines.append("    }")
        body_lines.append("    return 0;")

        self.output.append("int main(void) {")
        self.output.extend(body_lines)
        self.output.append("}")
        self.output.append("")

    def generate_self_method_call(self, ctx):
        method_name = ctx.ID().getText()

        arguments = self.generate_arguments(
            ctx.arguments()
        )

        owner, c_name = self.selected_method(
            ctx,
            self.current_class
        )

        receiver = "self"

        call_arguments = [
            receiver
        ] + arguments

        return (
            f"{c_name}"
            f"({', '.join(call_arguments)})"
        )

    def resolve_field_type(self, class_name, field_name):
        fields = self.class_fields.get(class_name, [])

        for type_name, name in fields:
            if name == field_name:
                return type_name

        return None

    def generate_object_method_call(self, ctx):
        receiver = ctx.ID().getText()
        func_call = ctx.func_call()

        method_name = func_call.ID().getText()

        is_self_field = ctx.getChild(0).getText() == "self"

        if is_self_field:
            receiver_type = self.resolve_field_type(
                self.current_class,
                receiver
            )
        else:
            receiver_type = self.local_types.get(receiver)

        if receiver_type is None:
            return None

        owner, c_name = self.selected_method(
            func_call,
            receiver_type
        )

        arguments = self.generate_arguments(
            func_call.arguments()
        )

        if is_self_field:
            receiver_argument = f"&self->{receiver}"
        elif receiver in self.pointer_objects:
            receiver_argument = receiver
        else:
            receiver_argument = f"&{receiver}"


        call_arguments = [
            receiver_argument
        ] + arguments

        return (
            f"{c_name}"
            f"({', '.join(call_arguments)})"
        )
    
    def generate_inherited_prototypes(self, class_name):
        available_methods = self.collect_inherited_methods(
            class_name
        )

        own_methods = self.class_method_contexts.get(
            class_name, {}
        )

        for signature, method_ctx in available_methods.items():
            if signature in own_methods:
                continue

            method_name, parameter_types = signature

            return_type = method_ctx.return_type().getText()

            if return_type == "-":
                return_type = "void"

            c_name = self.inherited_method_c_name(
                class_name,
                method_name,
                parameter_types
            )

            parameters = [f"{class_name} *self"]

            parlist = method_ctx.parameters().parlist()

            for type_ctx, id_ctx in zip(
                parlist.types(),
                parlist.ID()
            ):
                type_name = type_ctx.getText()
                parameter_name = id_ctx.getText()

                if type_name in self.class_names:
                    parameters.append(
                        f"{type_name} *{parameter_name}"
                    )
                else:
                    parameters.append(
                        f"{type_name} {parameter_name}"
                    )

            self.output.append(
                f"{return_type} {c_name}"
                f"({', '.join(parameters)});"
            )

        self.output.append("")    
        
    def inherited_method_c_name(
        self, class_name, method_name, parameter_types
    ):
        suffix = "_".join(
            f"{len(t)}_{t}"
            for t in parameter_types
        ) or "0"

        return f"{class_name}_{method_name}__inh_{suffix}"

    def collect_inherited_methods(self, class_name):
        methods = {}

        for parent in self.class_parents.get(class_name, []):
            parent_methods = self.collect_inherited_methods(parent)

            for signature, method_ctx in parent_methods.items():
                if signature not in methods:
                    methods[signature] = method_ctx

        own_methods = self.class_method_contexts.get(
            class_name, {}
        )

        methods.update(own_methods)

        return methods

    def get_code(self):
        return "\n".join(self.output)
