"""Plan and run publishing checks whose dependencies are declared as artifacts."""

from graphlib import TopologicalSorter


def convert(layout):
    """Produce converted pages from a valid synthetic layout."""
    if not isinstance(layout, list) or not layout or not all(isinstance(page, str) for page in layout):
        raise ValueError("layout has no convertible pages")
    return layout


def pages(converted, expected):
    """Reject converted packages containing a blank page."""
    if type(expected) is not int or expected < 1:
        raise ValueError("metadata must declare a positive page count")
    if not isinstance(converted, list) or not all(isinstance(page, str) for page in converted):
        raise ValueError("invalid converted pages")
    if len(converted) != expected:
        raise ValueError("converted page count differs from metadata")
    if any(not page.strip() for page in converted):
        raise ValueError("blank converted page")


def license_check(cover):
    """Require the synthetic cover to be licensed for print."""
    if cover != "print-cleared":
        raise ValueError("cover is not cleared for print")


# The handler arguments follow the ordering of the declared input ports.
OPERATIONS = {
    "convert": (convert, 1, True),
    "pages": (pages, 2, False),
    "license": (license_check, 1, False),
}


def run(package):
    """Validate the entire graph and return one outcome for every declared check."""
    artifacts = dict(package["artifacts"])
    by_name = {}
    producers = {}
    for step in package["checks"]:
        name, kind, inputs = step["name"], step["kind"], step["inputs"]
        output = step.get("output")
        handler, arity, provides_output = OPERATIONS[kind]
        if (not isinstance(name, str) or not name or name in by_name
                or not isinstance(inputs, list) or len(inputs) != arity
                or (output is not None) != provides_output):
            raise ValueError(f"invalid or duplicate check: {name}")
        if output is not None:
            if not isinstance(output, str) or not output or output in artifacts or output in producers:
                raise ValueError(f"invalid or duplicate producer for {output}")
            producers[output] = name
        by_name[name] = (handler, inputs, output)

    graph = TopologicalSorter()
    for name, (_, inputs, _) in by_name.items():
        missing = [item for item in inputs if item not in artifacts and item not in producers]
        if missing:
            raise ValueError(f"{name}: no producer for {missing}")
        graph.add(name, *(producers[item] for item in inputs if item in producers))
    order = tuple(graph.static_order())

    outcomes = {}
    for name in order:
        handler, inputs, output = by_name[name]
        missing = [item for item in inputs if item not in artifacts]
        if missing:
            outcomes[name] = {"status": "blocked", "reason": f"missing {', '.join(missing)}"}
            continue
        try:
            value = handler(*(artifacts[item] for item in inputs))
        except ValueError as error:
            outcomes[name] = {"status": "failed", "reason": str(error)}
        else:
            if output is not None:
                artifacts[output] = value
            outcomes[name] = {"status": "passed"}
    return outcomes
