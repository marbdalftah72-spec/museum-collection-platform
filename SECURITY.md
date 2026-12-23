# Security policy

Museum Collection Platform is a local, dependency-free Python library and
CLI. It does not open network ports by itself; the dispatch layer is
transport-agnostic and inherits the security properties of whatever
framework or process hosts it.

If you find a vulnerability (for example in JSON loading, validation or
the dispatch layer), please report it privately to the repository owner
through GitHub rather than opening a public issue with exploit details.
Include the affected module, a minimal reproduction and the Python
version used.
