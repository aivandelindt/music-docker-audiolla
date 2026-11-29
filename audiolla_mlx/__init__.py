"""Host-side Apple Silicon helpers (Metal Demucs daemon, etc.).

Not part of the audiolla Docker image — excluded from the build context.

Named ``audiolla_mlx`` so ``PYTHONPATH=.`` does not shadow Apple's ``mlx``.
"""
