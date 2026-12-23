def read_text(path: str, extension: str) -> str:
    """Extract the text of a file with textract.

    The name of the extra that installs it is the same as ``extension``.
    """
    try:
        import textract
    except ImportError as e:
        raise ImportError(f"Reading .{extension} files needs an optional package. Install it with: "
                          f"pip install 'ovos-document-chunkers[{extension}]'") from e
    return textract.process(path, extension=extension, encoding='utf-8').decode("utf-8")
