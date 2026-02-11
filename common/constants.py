"""
Common utilities shared between client and server
"""

class MessageTypes:
    """Message type constants"""
    TEXT = "text"
    SYSTEM = "system"
    ERROR = "error"

class ResponseCodes:
    """HTTP response codes"""
    OK = 200
    CREATED = 201
    BAD_REQUEST = 400
    UNAUTHORIZED = 401
    FORBIDDEN = 403
    NOT_FOUND = 404
    INTERNAL_ERROR = 500

class Config:
    """Configuration constants"""
    MIN_USERNAME_LENGTH = 3
    MIN_PASSWORD_LENGTH = 6
    MAX_MESSAGE_LENGTH = 2000
    MAX_MESSAGES_STORED = 1000
    TOKEN_LENGTH = 32
