"""Excepciones personalizadas y mapeo a códigos HTTP."""
from fastapi import HTTPException


class InclulabError(Exception):
    def __init__(self, code: str, message: str, status_code: int = 400):
        self.code = code
        self.message = message
        self.status_code = status_code
        super().__init__(message)