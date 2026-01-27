class BaseScanner:
    """Base scanner interface.


    Concrete scanner services must implement `scan()` and return a
    serializable Python object (dict/str) describing the results.
    """

    def scan(self, target: str, **kwargs):
        raise NotImplementedError("scan() must be implemented by subclasses")
