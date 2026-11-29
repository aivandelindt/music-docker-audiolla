"""Host-side Demucs-MLX Metal daemon for Apple Silicon.

Runs outside Docker so it can use Metal. The audiolla container calls it
over HTTP when ``AUDIOLLA_DEMUCS_MLX_URL`` is set.
"""

__version__ = "0.1.0"
