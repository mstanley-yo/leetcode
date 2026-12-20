def replay(cls: type, names: list[str], arg_lists: list[list]) -> list:
    """Design problems: the first name constructs cls, later names call methods on that instance.

    Returns one result per name; the constructor and void methods give None, as on the website.
    """
    results = []
    obj = None
    for name, args in zip(names, arg_lists):
        if obj is None:
            obj = cls(*args)
            results.append(None)
        else:
            results.append(getattr(obj, name)(*args))
    return results
