from eed_basic_utils.os import get_git_root


def hello_world() -> str:
    """Return a greeting that identifies the Git repository root.

    Returns
    -------
    str
        Greeting containing the Git repository root.
    """
    git_root = get_git_root()
    return f"Hello from {git_root}!"
