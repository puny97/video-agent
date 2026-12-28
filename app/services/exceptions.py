class TransientProcessingError(Exception):
    """An error that may succeed if the task is retried."""


class PermanentProcessingError(Exception):
    """An error that should not be retried."""