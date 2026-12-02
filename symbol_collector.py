
from oosListener import oosListener
from symbol_table import Symbol, SymbolTable


class SymbolCollector(oosListener):

    def __init__(self):
        self.table = SymbolTable()
        self.errors = []

        self.current_class = None

        # Keep scopes for semantic analysis later
        self.class_scopes = {}
        self.class_parents = {}
        self.method_scopes = {}
        self.method_overloads = {}
        self.method_context_scopes = {}
        self.method_return_types = {}

        # Support multiple constructors per class.
        self.constructor_scopes = {}

        # Associate each constructor parse-tree node
        # with its own scope.
        self.constructor_context_scopes = {}


    def add_symbol(self, name, kind, type_name, ctx):
        symbol = Symbol(
            name=name,
            kind=kind,
            type_name=type_name,
            line=ctx.start.line
        )

        if not self.table.define(symbol):
            self.errors.append(
                f"Line {ctx.start.line}: "
                f"Duplicate declaration of '{name}'"
            )

    # --------------------------
    # Classes
    # --------------------------

    def enterClass_def(self, ctx):
        name = ctx.class_name(0).getText()
        self.class_parents[name] = [parent.getText() for parent in ctx.class_name()[1:]]

        self.add_symbol(name, "class", name, ctx)

        self.current_class = name
        self.table.enter_scope(name)

        self.class_scopes[name] = self.table.current_scope

    def exitClass_def(self, ctx):
        self.table.exit_scope()
        self.current_class = None

    def enterClass_main_def(self, ctx):
        name = ctx.getChild(1).getText()

        self.add_symbol(name, "class", name, ctx)

        self.current_class = name
        self.table.enter_scope(name)

        self.class_scopes[name] = self.table.current_scope

    def exitClass_main_def(self, ctx):
        self.table.exit_scope()
        self.current_class = None

    # --------------------------
    # Constructors
    # --------------------------


    def enterConstructor_def(self, ctx):
        name = "__init__"

        # Register the constructor symbol only once.
        # Additional constructors are stored separately.
        class_scope = self.class_scopes[self.current_class]

        if name not in class_scope.symbols:
            self.add_symbol(
                name, "constructor", self.current_class, ctx
            )

        # Create a distinct scope for each constructor.
        self.enter_method_scope(name, ctx, register=False)

        scope = self.table.current_scope

        self.constructor_scopes.setdefault(
            self.current_class, []
        ).append(scope)

        self.constructor_context_scopes[ctx] = scope

        # Preserve compatibility with the existing tests
        # that expect the first constructor in method_scopes.
        self.method_scopes.setdefault(
            (self.current_class, name), scope
        )


    def exitConstructor_def(self, ctx):
        self.table.exit_scope()

    # --------------------------
    # Methods
    # --------------------------

    def enterMethod_def(self, ctx):
        name = ctx.ID().getText()
        return_type = ctx.return_type().getText()

        key = (self.current_class, name)
        signature = tuple(t.getText() for t in ctx.parameters().parlist().types())
        overloads = self.method_overloads.setdefault(key, {})
        if signature in overloads:
            self.errors.append(
                f"Line {ctx.start.line}: Duplicate declaration of '{name}' "
                f"with parameter types {signature}"
            )
        elif not overloads:
            self.add_symbol(name, "method", return_type, ctx)

        self.enter_method_scope(name, ctx, register=False)
        scope = self.table.current_scope
        self.method_context_scopes[ctx] = scope
        self.method_return_types[id(scope)] = return_type
        overloads.setdefault(signature, (scope, return_type))
        self.method_scopes.setdefault(key, scope)

    def exitMethod_def(self, ctx):
        self.table.exit_scope()

    def enterMethod_main_def(self, ctx):
        name = "main"

        self.add_symbol(name, "method", "-", ctx)

        self.enter_method_scope(name, ctx)

    def exitMethod_main_def(self, ctx):
        self.table.exit_scope()


    def enter_method_scope(self, name, ctx, register=True):
        self.table.enter_scope(name)

        if register:
            self.method_scopes[
                (self.current_class, name)
            ] = self.table.current_scope

        # Implicit self parameter
        self.add_symbol(
            "self", "parameter", self.current_class, ctx
        )

        if hasattr(ctx, "parameters") and ctx.parameters():
            parlist = ctx.parameters().parlist()

            types = parlist.types()
            identifiers = parlist.ID()

            for type_ctx, id_ctx in zip(types, identifiers):
                self.add_symbol(
                    id_ctx.getText(),
                    "parameter",
                    type_ctx.getText(),
                    ctx
                )


    # --------------------------
    # Variable declarations
    # --------------------------

    def enterDecl_line(self, ctx):
        type_name = ctx.types().getText()

        if self.table.current_scope.name == self.current_class:
            kind = "field"
        else:
            kind = "variable"

        for identifier in ctx.ID():
            self.add_symbol(
                identifier.getText(),
                kind,
                type_name,
                ctx
            )

    def method_candidates(self, class_name, name):
        """Return visible signatures in depth-first, declared-parent order."""
        candidates = {}
        visited = set()

        def visit(owner):
            if owner in visited:
                return
            visited.add(owner)
            for signature, (_, return_type) in self.method_overloads.get((owner, name), {}).items():
                candidates.setdefault(signature, (owner, return_type))
            for parent in self.class_parents.get(owner, []):
                visit(parent)

        visit(class_name)
        return candidates

    def method_c_name(self, owner, name, signature):
        if len(self.method_overloads.get((owner, name), {})) <= 1:
            return f"{owner}_{name}"
        suffix = "_".join(f"{len(t)}_{t}" for t in signature) or "0"
        return f"{owner}_{name}__ov_{suffix}"
