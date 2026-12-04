
from oosListener import oosListener


class SemanticAnalyzer(oosListener):

    def __init__(self, collector):
        self.collector = collector
        self.errors = list(collector.errors)

        self.current_class = None
        self.current_scope = collector.table.global_scope
        self.resolved_calls = {}
        self.validate_inheritance()

    def validate_inheritance(self):
        graph = self.collector.class_parents
        symbols = self.collector.table.global_scope.symbols

        visiting = set()
        visited = set()

        # Check direct inheritance relationships.
        for class_name, parents in graph.items():
            line = symbols[class_name].line

            if class_name in parents:
                self.errors.append(
                    f"Semantic error at line {line}: "
                    f"Class '{class_name}' cannot inherit itself"
                )

            if len(parents) != len(set(parents)):
                self.errors.append(
                    f"Semantic error at line {line}: "
                    f"Duplicate parent in class '{class_name}'"
                )

            for parent in parents:
                if parent == class_name:
                    continue

                parent_symbol = symbols.get(parent)

                if parent_symbol is None:
                    continue

                if parent_symbol.line > line:
                    self.errors.append(
                        f"Semantic error at line {line}: "
                        f"Parent class '{parent}' must be "
                        f"declared before class '{class_name}'"
                    )
                    
        # Detect indirect inheritance cycles.
        def dfs(class_name):
            if class_name in visiting:
                line = symbols[class_name].line

                self.errors.append(
                    f"Semantic error at line {line}: "
                    f"Circular inheritance involving "
                    f"'{class_name}'"
                )
                return

            if class_name in visited:
                return

            visiting.add(class_name)

            for parent in graph.get(class_name, []):
                if parent == class_name:
                    continue

                if parent in graph:
                    dfs(parent)

            visiting.remove(class_name)
            visited.add(class_name)

        for class_name in graph:
            dfs(class_name)

    # --------------------------
    # Existing type checks
    # --------------------------

    def check_type(self, name, line):
        if name == "int":
            return

        symbol = self.collector.table.global_scope.symbols.get(name)

        if symbol is None or symbol.kind != "class":
            self.errors.append(
                f"Semantic error at line {line}: "
                f"Unknown type '{name}'"
            )

    def enterTypes(self, ctx):
        if ctx.class_name() is not None:
            self.check_type(
                ctx.class_name().getText(),
                ctx.start.line
            )

    # --------------------------
    # Class scopes
    # --------------------------

    def enterClass_def(self, ctx):
        for parent_ctx in ctx.class_name()[1:]:
            self.check_type(
                parent_ctx.getText(),
                parent_ctx.start.line
            )

        name = ctx.class_name(0).getText()
        self.enter_class_scope(name)

    def exitClass_def(self, ctx):
        self.exit_class_scope()

    def enterClass_main_def(self, ctx):
        name = ctx.getChild(1).getText()
        self.enter_class_scope(name)

    def exitClass_main_def(self, ctx):
        self.exit_class_scope()

    def enter_class_scope(self, name):
        self.current_class = name
        self.current_scope = self.collector.class_scopes[name]

    def exit_class_scope(self):
        self.current_scope = self.collector.table.global_scope
        self.current_class = None

    # --------------------------
    # Method scopes
    # --------------------------

    def enterConstructor_def(self, ctx):
        self.check_type(
            ctx.class_name().getText(),
            ctx.start.line
        )
        self.current_scope = self.collector.constructor_context_scopes[ctx]

    def exitConstructor_def(self, ctx):
        self.exit_method_scope()

    def enterMethod_def(self, ctx):
        self.current_scope = self.collector.method_context_scopes[ctx]

    def exitMethod_def(self, ctx):
        self.exit_method_scope()

    def enterMethod_main_def(self, ctx):
        self.enter_method_scope("main")

    def exitMethod_main_def(self, ctx):
        self.exit_method_scope()

    def enter_method_scope(self, name):
        self.current_scope = self.collector.method_scopes[
            (self.current_class, name)
        ]

    def exit_method_scope(self):
        self.current_scope = self.collector.class_scopes[
            self.current_class
        ]

    # --------------------------
    # Variable resolution
    # --------------------------

    def check_variable(self, token):
        name = token.getText()
        symbol = self.current_scope.resolve(name)

        if symbol is None or symbol.kind not in (
            "variable", "parameter", "field"
        ):
            self.errors.append(
                f"Semantic error at line {token.symbol.line}: "
                f"Undeclared variable '{name}'"
            )

    def check_identifier_usage(self, ctx):
        identifiers = ctx.ID()

        if not identifiers:
            return

        # Case 1: self.field
        if ctx.getChild(0).getText() == "self":
            class_name = self.current_class
            field_name = identifiers[0].getText()

        # Case 2: object.field
        elif len(identifiers) == 2:
            self.check_variable(identifiers[0])

            object_name = identifiers[0].getText()

            symbol = self.current_scope.resolve(
                object_name
            )

            if symbol is None or symbol.kind not in (
                "variable", "parameter", "field"
            ):
                return

            class_name = symbol.type_name
            field_name = identifiers[1].getText()

        # Case 3: simple variable
        else:
            self.check_variable(identifiers[0])
            return

        if class_name not in self.collector.class_scopes:
            self.errors.append(
                f"Semantic error at line {ctx.start.line}: "
                f"Type '{class_name}' has no fields"
            )
            return

        field_symbol = self.resolve_field_symbol(
            class_name,
            field_name
        )

        if field_symbol is None:
            self.errors.append(
                f"Semantic error at line {ctx.start.line}: "
                f"Unknown field '{field_name}' "
                f"in class '{class_name}'"
            )

    def enterReference(self, ctx):
        self.check_identifier_usage(ctx)

    def enterAssign_target(self, ctx):
        self.check_identifier_usage(ctx)


    def resolve_call(self, class_name, func_call, report=False):
        name = func_call.ID().getText()
        candidates = self.collector.method_candidates(class_name, name)
        arguments = func_call.arguments().arglist().expression()
        actual_types = tuple(self.get_expression_type(arg) for arg in arguments)
        matches = [(sig, owner, ret) for sig, (owner, ret) in candidates.items()
                   if len(sig) == len(actual_types) and all(
                       actual is None or actual == expected
                       for actual, expected in zip(actual_types, sig))]
        if len(matches) == 1:
            signature, owner, return_type = matches[0]
            result = (owner, name, signature, return_type)
            self.resolved_calls[func_call] = result
            return result
        if report:
            if not candidates:
                message = f"Unknown method '{name}' in class '{class_name}'"
            elif not any(len(sig) == len(arguments) for sig in candidates):
                message = f"Argument count mismatch for method '{name}': got {len(arguments)}"
            elif not matches:
                message = f"Argument type mismatch in method '{name}': got {actual_types}"
            else:
                message = f"Ambiguous overload for method '{name}' with argument types {actual_types}"
            self.errors.append(f"Semantic error at line {func_call.start.line}: {message}")
        return None

    def resolve_field_symbol(self, class_name, field_name):
        scope = self.collector.class_scopes.get(class_name)

        if scope is not None:
            symbol = scope.symbols.get(field_name)

            if symbol is not None and symbol.kind == "field":
                return symbol

        for parent in self.collector.class_parents.get(
            class_name, []
        ):
            symbol = self.resolve_field_symbol(
                parent,
                field_name
            )

            if symbol is not None:
                return symbol

        return None

    def object_receiver_type(self, ctx):
        name = ctx.ID().getText()

        if ctx.getChild(0).getText() == "self":
            symbol = self.resolve_field_symbol(
                self.current_class,
                name
            )
        else:
            symbol = self.current_scope.resolve(name)

        if symbol is not None and symbol.kind in (
            "variable", "parameter", "field"
        ):
            return symbol.type_name

        return None

    def enterObject_method_call(self, ctx):
        receiver = ctx.ID()
        name = receiver.getText()

        if ctx.getChild(0).getText() == "self":
            symbol = self.resolve_field_symbol(
                self.current_class,
                name
            )

            if symbol is None:
                self.errors.append(
                    f"Semantic error at line {ctx.start.line}: "
                    f"Unknown field '{name}' "
                    f"in class '{self.current_class}'"
                )
                return
        else:
            symbol = self.current_scope.resolve(name)

        if symbol is None:
            self.check_variable(receiver)
            return

        # Only variables, parameters and fields can be receivers.
        if symbol.kind not in ("variable", "parameter", "field"):
            self.errors.append(
                f"Semantic error at line {receiver.symbol.line}: "
                f"Invalid method receiver '{name}'"
            )
            return

        # An integer cannot have methods.
        if symbol.type_name == "int":
            self.errors.append(
                f"Semantic error at line {receiver.symbol.line}: "
                f"Invalid method receiver '{name}': "
                f"expected an object, got int"
            )
            return


        self.resolve_call(symbol.type_name, ctx.func_call(), report=True)

    def get_factor_type(self, ctx):
        if ctx.INTEGER() is not None:
            return "int"

        if ctx.expression() is not None:
            return self.get_expression_type(ctx.expression())


        object_call = ctx.object_method_call()
        if object_call is not None:
            receiver_type = self.object_receiver_type(object_call)
            result = self.resolve_call(receiver_type, object_call.func_call()) if receiver_type else None
            return result[3] if result else None

        func_call = ctx.func_call()
        if func_call is not None:
            name = func_call.ID().getText()
            symbol = self.collector.table.global_scope.symbols.get(name)
            if ctx.getChild(0) == func_call and symbol is not None and symbol.kind == "class":
                return name
            result = self.resolve_call(self.current_class, func_call)
            return result[3] if result else None

        reference = ctx.reference()

        if reference is None:
            # Method calls will be checked later.
            return None

        name = reference.getText()
        if name == "self":
            return self.current_class
        if "." in name:
            receiver, field = name.split(".", 1)
            symbol = self.current_scope.resolve(receiver)
            owner = self.current_class if receiver == "self" else (symbol.type_name if symbol else None)
            visited = set()
            def find_field(class_name):
                if class_name in visited:
                    return None
                visited.add(class_name)
                scope = self.collector.class_scopes.get(class_name)
                member = scope.symbols.get(field) if scope else None
                if member and member.kind == "field":
                    return member.type_name
                for parent in self.collector.class_parents.get(class_name, []):
                    found = find_field(parent)
                    if found is not None:
                        return found
                return None
            return find_field(owner)
        symbol = self.current_scope.resolve(name)
        return symbol.type_name if symbol and symbol.kind in ("variable", "parameter", "field") else None

    def enterFunc_call(self, ctx):
        name = ctx.ID().getText()

        parent = ctx.parentCtx
        if hasattr(parent, "object_method_call") and parent.object_method_call() is not None:
            return
        if type(parent).__name__ == "Object_method_callContext":
            return
        explicit_self = parent.getChild(0).getText() == "self"
        # Check whether this is a constructor call.
        class_symbol = (
            self.collector.table.global_scope.symbols.get(name)
        )

        if explicit_self or class_symbol is None or class_symbol.kind != "class":
            self.resolve_call(self.current_class, ctx, report=True)
            return

        # Main cannot be constructed.
        if name.lower() == "main":
            return

        # Get all constructors of the class.
        constructors = self.collector.constructor_scopes.get(
            name, []
        )

        if not constructors:
            return

        # Get the supplied arguments and their types.
        arguments = ctx.arguments().arglist().expression()
        actual_count = len(arguments)

        # Find constructors with the correct argument count.
        candidates = []

        for constructor_scope in constructors:
            parameters = [
                symbol
                for symbol in constructor_scope.symbols.values()
                if symbol.kind == "parameter"
                and symbol.name != "self"
            ]

            if len(parameters) == actual_count:
                candidates.append(parameters)

        # No constructor accepts this number of arguments.
        if not candidates:
            self.errors.append(
                f"Semantic error at line {ctx.start.line}: "
                f"Constructor argument count mismatch "
                f"for '{name}': no constructor accepts "
                f"{actual_count} argument(s)"
            )
            return

        # Infer the type of each supplied argument.
        actual_types = [
            self.get_expression_type(argument)
            for argument in arguments
        ]

        # Avoid extra errors when an argument type
        # cannot be determined yet.
        if None in actual_types:
            return

        # Find a constructor with matching parameter types.
        for parameters in candidates:
            expected_types = [
                parameter.type_name
                for parameter in parameters
            ]

            if expected_types == actual_types:
                return

        # Correct number of arguments, but wrong types.
        self.errors.append(
            f"Semantic error at line {ctx.start.line}: "
            f"No matching constructor for '{name}' "
            f"with argument types {actual_types}"
        )


    def get_term_type(self, ctx):
        factor_types = [
            self.get_factor_type(factor)
            for factor in ctx.factor()
        ]

        # A single factor needs no multiplication check.
        if len(factor_types) == 1:
            return factor_types[0]

        # Unknown types will be handled in later stages.
        if None in factor_types:
            return None

        if any(t != "int" for t in factor_types):
            self.errors.append(
                f"Semantic error at line {ctx.start.line}: "
                f"Arithmetic operators require int operands"
            )
            return None

        return "int"

    def get_expression_type(self, ctx):
        term_types = [
            self.get_term_type(term)
            for term in ctx.term()
        ]

        # Avoid reporting extra errors when a child
        # expression could not be typed.
        if None in term_types:
            return None

        has_sign = bool(ctx.optional_sign().getText())
        has_operations = len(term_types) > 1

        if not has_sign and not has_operations:
            return term_types[0]

        if any(t != "int" for t in term_types):
            self.errors.append(
                f"Semantic error at line {ctx.start.line}: "
                f"Arithmetic operators require int operands"
            )
            return None

        return "int"

    def enterPrint_stat(self, ctx):
        for expression in ctx.expression():
            expression_type = self.get_expression_type(
                expression
            )

            if expression_type is None:
                continue

            if expression_type != "int":
                self.errors.append(
                    f"Semantic error at line {ctx.start.line}: "
                    f"Print requires an int expression, "
                    f"got '{expression_type}'"
                )
    
    def enterInput_stat(self, ctx):
        target = ctx.assign_target()

        identifiers = [
            identifier.getText()
            for identifier in target.ID()
        ]

        symbol = None

        if target.getChild(0).getText() == "self":
            symbol = self.resolve_field_symbol(
                self.current_class,
                identifiers[0]
            )

        elif len(identifiers) == 2:
            object_symbol = self.current_scope.resolve(
                identifiers[0]
            )

            if object_symbol is not None:
                symbol = self.resolve_field_symbol(
                    object_symbol.type_name,
                    identifiers[1]
                )

        else:
            symbol = self.current_scope.resolve(
                identifiers[0]
            )

        if symbol is None:
            return

        if symbol.type_name != "int":
            self.errors.append(
                f"Semantic error at line {ctx.start.line}: "
                f"Input requires an int variable, "
                f"got '{symbol.type_name}'"
            )

    def enterBoolfactor(self, ctx):
        if ctx.rel_oper() is None:
            return

        left_type = self.get_expression_type(
            ctx.expression(0)
        )

        right_type = self.get_expression_type(
            ctx.expression(1)
        )

        if left_type is None or right_type is None:
            return

        if left_type != "int" or right_type != "int":
            self.errors.append(
                f"Semantic error at line {ctx.start.line}: "
                f"Comparison operators require int operands"
            )

    def enterAssignment_stat(self, ctx):
        target = ctx.assign_target()

        identifiers = [
            identifier.getText()
            for identifier in target.ID()
        ]

        symbol = None

        # Case 1: self.field
        if target.getChild(0).getText() == "self":
            symbol = self.resolve_field_symbol(
                self.current_class,
                identifiers[0]
            )

        # Case 2: object.field
        elif len(identifiers) == 2:
            object_symbol = self.current_scope.resolve(
                identifiers[0]
            )

            if object_symbol is not None:
                symbol = self.resolve_field_symbol(
                    object_symbol.type_name,
                    identifiers[1]
                )

        # Case 3: simple variable
        else:
            symbol = self.current_scope.resolve(
                identifiers[0]
            )

        if symbol is None:
            return

        if symbol.kind not in (
            "variable", "parameter", "field"
        ):
            return

        expected_type = symbol.type_name

        actual_type = self.get_expression_type(
            ctx.expression()
        )

        if actual_type is None:
            return

        if expected_type != actual_type:
            self.errors.append(
                f"Semantic error at line {ctx.start.line}: "
                f"Type mismatch: cannot assign "
                f"'{actual_type}' to '{expected_type}'"
            )


    def enterReturn_stat(self, ctx):
        method_scope = self.current_scope

        # Main cannot return a value.
        if method_scope.name == "main":
            self.errors.append(
                f"Semantic error at line {ctx.start.line}: "
                f"Main method cannot return a value"
            )
            return

        # Constructors are handled separately.
        if method_scope.name == "__init__":
            return

        class_scope = method_scope.parent

        if class_scope is None:
            return

        method_symbol = class_scope.symbols.get(
            method_scope.name
        )

        if method_symbol is None:
            return

        if method_symbol.kind != "method":
            return

        expected_type = (
            self.collector.method_return_types.get(
                id(method_scope),
                method_symbol.type_name
            )
        )

        # Void methods cannot return values.
        if expected_type == "-":
            self.errors.append(
                f"Semantic error at line {ctx.start.line}: "
                f"Void method cannot return a value"
            )
            return

        # Determine the actual return type.
        if ctx.getText() == "returnself":
            actual_type = self.current_class
        else:
            actual_type = self.get_expression_type(
                ctx.expression()
            )

        # Unknown expression types are checked elsewhere.
        if actual_type is None:
            return

        if expected_type != actual_type:
            self.errors.append(
                f"Semantic error at line {ctx.start.line}: "
                f"Return type mismatch: expected "
                f"'{expected_type}', got '{actual_type}'"
            )

