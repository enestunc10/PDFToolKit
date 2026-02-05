"""
Worker Thread Module
Uses standard Python threading (no Qt dependency)
"""

import threading


class Worker:
    """
    Generic Worker for running tasks in background threads.
    Uses callbacks for finished and error handling.
    """
    
    def __init__(self, func, *args, on_finished=None, on_error=None, **kwargs):
        """
        Initialize the worker.
        
        Args:
            func: The function to run in background
            *args: Arguments to pass to the function
            on_finished: Callback function(result) when task completes
            on_error: Callback function(error_message) when error occurs
            **kwargs: Keyword arguments to pass to the function
        """
        self.func = func
        self.args = args
        self.kwargs = kwargs
        self.on_finished = on_finished
        self.on_error = on_error
        self._thread = None
        
    def start(self):
        """Start the background task."""
        self._thread = threading.Thread(target=self._run, daemon=True)
        self._thread.start()
        
    def _run(self):
        """Internal method that runs in the thread."""
        try:
            result = self.func(*self.args, **self.kwargs)
            if self.on_finished:
                self.on_finished(result)
        except Exception as e:
            if self.on_error:
                self.on_error(str(e))
                
    def is_running(self):
        """Check if the worker is still running."""
        return self._thread is not None and self._thread.is_alive()

