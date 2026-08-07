"""
AgenticOS
Global Event Definitions

Author : Hema Shri
Day 3

Every event exchanged between agents must be
defined here.

Never hardcode event strings elsewhere.
"""

from enum import Enum


# ==========================================================
# Core Events
# ==========================================================

class CoreEvents(str, Enum):

    STARTUP = "CORE_STARTUP"

    SHUTDOWN = "CORE_SHUTDOWN"

    READY = "CORE_READY"

    HEALTH_CHECK = "CORE_HEALTH_CHECK"

    HEARTBEAT = "CORE_HEARTBEAT"


# ==========================================================
# Intent Events
# ==========================================================

class IntentEvents(str, Enum):

    REQUEST = "INTENT_REQUEST"

    RESPONSE = "INTENT_RESPONSE"

    FAILED = "INTENT_FAILED"

    CLASSIFY = "INTENT_CLASSIFY"


# ==========================================================
# Memory Events
# ==========================================================

class MemoryEvents(str, Enum):

    SAVE = "MEMORY_SAVE"

    SAVED = "MEMORY_SAVED"

    READ = "MEMORY_READ"

    RESULT = "MEMORY_RESULT"

    UPDATE = "MEMORY_UPDATE"

    UPDATED = "MEMORY_UPDATED"

    DELETE = "MEMORY_DELETE"

    DELETED = "MEMORY_DELETED"

    SEARCH = "MEMORY_SEARCH"

    CLEAR = "MEMORY_CLEAR"


# ==========================================================
# File Events
# ==========================================================

class FileEvents(str, Enum):

    CREATE = "FILE_CREATE"

    CREATED = "FILE_CREATED"

    READ = "FILE_READ"

    CONTENT = "FILE_CONTENT"

    WRITE = "FILE_WRITE"

    WRITTEN = "FILE_WRITTEN"

    DELETE = "FILE_DELETE"

    DELETED = "FILE_DELETED"

    MOVE = "FILE_MOVE"

    MOVED = "FILE_MOVED"

    COPY = "FILE_COPY"

    COPIED = "FILE_COPIED"

    RENAME = "FILE_RENAME"

    RENAMED = "FILE_RENAMED"

    SEARCH = "FILE_SEARCH"

    FOUND = "FILE_FOUND"

    LIST = "FILE_LIST"

    LIST_RESULT = "FILE_LIST_RESULT"


# ==========================================================
# Application Events
# ==========================================================

class ApplicationEvents(str, Enum):

    START = "APPLICATION_START"

    STARTED = "APPLICATION_STARTED"

    STOP = "APPLICATION_STOP"

    STOPPED = "APPLICATION_STOPPED"

    STATUS = "APPLICATION_STATUS"

    STATUS_RESULT = "APPLICATION_STATUS_RESULT"

    LIST = "APPLICATION_LIST"

    LIST_RESULT = "APPLICATION_LIST_RESULT"


# ==========================================================
# Network Events
# ==========================================================

class NetworkEvents(str, Enum):

    STATUS = "NETWORK_STATUS"

    STATUS_RESULT = "NETWORK_STATUS_RESULT"

    PING = "NETWORK_PING"

    PING_RESULT = "NETWORK_PING_RESULT"

    SCAN = "NETWORK_SCAN"

    SCAN_RESULT = "NETWORK_SCAN_RESULT"

    INTERNET_CHECK = "INTERNET_CHECK"

    INTERNET_OK = "INTERNET_OK"

    INTERNET_FAILED = "INTERNET_FAILED"


# ==========================================================
# Device Events
# ==========================================================

class DeviceEvents(str, Enum):

    SCAN = "DEVICE_SCAN"

    RESULT = "DEVICE_RESULT"

    CPU_INFO = "DEVICE_CPU_INFO"

    RAM_INFO = "DEVICE_RAM_INFO"

    GPU_INFO = "DEVICE_GPU_INFO"

    STORAGE_INFO = "DEVICE_STORAGE_INFO"

    USB_INFO = "DEVICE_USB_INFO"

    BATTERY_INFO = "DEVICE_BATTERY_INFO"


# ==========================================================
# Security Events
# ==========================================================

class SecurityEvents(str, Enum):

    SCAN = "SECURITY_SCAN"

    RESULT = "SECURITY_RESULT"

    FIREWALL_STATUS = "FIREWALL_STATUS"

    PROCESS_SCAN = "PROCESS_SCAN"

    LOGIN_EVENTS = "LOGIN_EVENTS"

    ALERT = "SECURITY_ALERT"

    THREAT_FOUND = "SECURITY_THREAT_FOUND"

    THREAT_CLEARED = "SECURITY_THREAT_CLEARED"


# ==========================================================
# Scheduler Events
# ==========================================================

class SchedulerEvents(str, Enum):

    ANALYZE = "SCHEDULER_ANALYZE"

    RECOMMEND = "SCHEDULER_RECOMMEND"

    RECOMMENDATION = "SCHEDULER_RECOMMENDATION"

    OPTIMIZE = "SCHEDULER_OPTIMIZE"


# ==========================================================
# Resource Monitor Events
# ==========================================================

class ResourceEvents(str, Enum):

    CPU = "RESOURCE_CPU"

    MEMORY = "RESOURCE_MEMORY"

    DISK = "RESOURCE_DISK"

    NETWORK = "RESOURCE_NETWORK"

    GPU = "RESOURCE_GPU"

    BATTERY = "RESOURCE_BATTERY"

    TEMPERATURE = "RESOURCE_TEMPERATURE"

    UPDATE = "RESOURCE_UPDATE"


# ==========================================================
# Agent Bus Events
# ==========================================================

class BusEvents(str, Enum):

    REGISTER = "BUS_REGISTER"

    UNREGISTER = "BUS_UNREGISTER"

    HEARTBEAT = "BUS_HEARTBEAT"

    MESSAGE_SENT = "BUS_MESSAGE_SENT"

    MESSAGE_RECEIVED = "BUS_MESSAGE_RECEIVED"

    BROADCAST = "BUS_BROADCAST"

    ERROR = "BUS_ERROR"


# ==========================================================
# Generic Status
# ==========================================================

class Status(str, Enum):

    SUCCESS = "SUCCESS"

    FAILED = "FAILED"

    RUNNING = "RUNNING"

    STOPPED = "STOPPED"

    READY = "READY"

    BUSY = "BUSY"

    IDLE = "IDLE"

    UNKNOWN = "UNKNOWN"