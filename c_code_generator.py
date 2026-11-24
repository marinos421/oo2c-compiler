from ast import arguments

from oosListener import oosListener


class CCodeGenerator(oosListener):
    def __init__(self):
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

    def enterClass_def(self, ctx):
        class_name = ctx.class_name(0).getText()
        self.current_class = class_name
        self.class_names.add(class_name)
        
        parents = [
            parent.getText()
            for parent in ctx.class_name()[1:]
        ]

        self.class_parents[class_name] = parents

        self.class_methods[class_name] = {
            method.ID().getText()
            for method in ctx.class_body().method_def()
        }

        fields = []

        # Inherited fields first.
        for parent in parents:
            for type_name, field_name in self.class_fields.get(
                parent, []
            ):
                fields.append(
                    (type_name, field_name)
                )

        # Fields declared directly in this class.
        for declaration in ctx.declarations().decl_line():
            type_name = declaration.types().getText()

            for identifier in declaration.ID():
                field_name = identifier.getText()

                fields.append(
                    (type_name, field_name)
                )

        self.class_fields[class_name] = fields

        self.output.append(
            f"typedef struct {class_name} {{"
        )

        for type_name, field_name in fields:
            self.output.append(
                f"    {type_name} {field_name};"
            )

        self.output.append(
            f"}} {class_name};"
        )
        self.output.append("")

    def exitClass_def(self, ctx):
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
                    continue

                body_lines.append(code)

        self.output.append(f"{signature} {{")
        self.output.extend(body_lines)
        self.output.append("}")
        self.output.append("")
        
        
    def enterMethod_def(self, ctx):
        method_name = ctx.ID().getText()
        return_type = ctx.return_type().getText()
        if return_type == "-":
            return_type = "void"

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

        signature = (
            f"{return_type} {self.current_class}_{method_name}"
            f"({', '.join(parameters)})"
        )

        # Keep the prototype, as in the earlier generator.
        self.output.append(f"{signature};")
        self.output.append("")

        statements = ctx.method_body().statements()
        if statements is None:
            return

        
        statement_list = statements.statement()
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

        statement_list = statements.statement()

        for statement in statement_list:
            code = self.generate_statement(statement, indent=1)

            if code is None:
                return

            body_lines.append(code)

        self.output.append(f"{signature} {{")
        self.output.extend(body_lines)
        self.output.append("}")
        self.output.append("")

    def get_constructor_call(self, expression):
    # Constructor call must currently be a simple:
    # ClassName(arguments)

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
        # Simple variable reference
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
            expression = ctx.return_stat().expression()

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


    def generate_term(self, ctx):
        pieces = [
            self.generate_factor(ctx.factor(0))
        ]

        for operator, factor in zip(
            ctx.mul_oper(),
            ctx.factor()[1:]
        ):
            pieces.append(
                f" {operator.getText()} "
                f"{self.generate_factor(factor)}"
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
                    continue

                body_lines.append(code)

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

        owner = self.resolve_method_owner(
            self.current_class,
            method_name
        )

        if owner is None:
            owner = self.current_class

        receiver = "self"

        if owner != self.current_class:
            receiver = (
                f"({owner} *)self"
            )

        call_arguments = [
            receiver
        ] + arguments

        return (
            f"{owner}_{method_name}"
            f"({', '.join(call_arguments)})"
        )
    
    def resolve_method_owner(
        self,
        class_name,
        method_name
    ):
        if method_name in self.class_methods.get(
            class_name, set()
        ):
            return class_name

        for parent in self.class_parents.get(
            class_name, []
        ):
            owner = self.resolve_method_owner(
                parent,
                method_name
            )

            if owner is not None:
                return owner

        return None
    
    def generate_object_method_call(self, ctx):
        receiver = ctx.ID().getText()
        func_call = ctx.func_call()

        method_name = func_call.ID().getText()

        receiver_type = self.local_types.get(
            receiver
        )

        if receiver_type is None:
            return None

        owner = self.resolve_method_owner(
            receiver_type,
            method_name
        )

        if owner is None:
            return None

        arguments = self.generate_arguments(
            func_call.arguments()
        )

        if receiver in self.pointer_objects:
            receiver_argument = receiver
        else:
            receiver_argument = f"&{receiver}"

        # Inherited method.
        if owner != receiver_type:
            receiver_argument = (
                f"({owner} *){receiver_argument}"
            )

        call_arguments = [
            receiver_argument
        ] + arguments

        return (
            f"{owner}_{method_name}"
            f"({', '.join(call_arguments)})"
        )
    
    def get_code(self):
        return "\n".join(self.output)
    
    
